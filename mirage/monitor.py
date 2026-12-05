"""Read-only GPU monitor with a local dashboard: `py -m mirage monitor` -> http://127.0.0.1:17865

Data sources: Windows performance counters (per-process 3D-engine utilisation and dedicated VRAM) and
nvidia-smi. Documented, read-only OS interfaces: nothing here touches a game process, its memory or
its files, and nothing changes any GPU setting.
"""
import json
import re
import sqlite3
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .telemetry import NO_WINDOW, read_nvidia_smi

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "work" / "monitor.db"
INTERVAL_S = 5  # shortcut: "active minutes" assume this fixed interval; store per-row dt if it ever varies
MIB = 2 ** 20

PS_LOOP = r"""
$ErrorActionPreference = 'SilentlyContinue'
$paths = '\GPU Engine(*engtype_3D)\Utilization Percentage', '\GPU Process Memory(*)\Dedicated Usage',
         '\GPU Adapter Memory(*)\Dedicated Usage'
while ($true) {
  $s = Get-Counter $paths
  if ($s) {
    $names = @{}; Get-Process | ForEach-Object { $names["$($_.Id)"] = $_.ProcessName }
    $c = @($s.CounterSamples | ForEach-Object { "$($_.Path)`t$($_.CookedValue)" })
    [Console]::Out.WriteLine((@{ c = $c; p = $names } | ConvertTo-Json -Compress))
    [Console]::Out.Flush()
  }
  Start-Sleep -Seconds %d
}
"""

_PROC = re.compile(r"pid_(\d+)_luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys", re.I)
_LUID = re.compile(r"luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys", re.I)


def parse_counters(lines, names):
    """-> ({luid: adapter dedicated bytes}, {(pid, luid): {"name", "util", "vram"}})"""
    adapters, apps = {}, {}
    for line in lines:
        path, _, val = line.rpartition("\t")
        p, v = path.lower(), float(val)
        if "\\gpu adapter memory(" in p:
            m = _LUID.search(p)
            if m:
                adapters[m[1]] = adapters.get(m[1], 0.0) + v
            continue
        m = _PROC.search(p)
        if not m:
            continue
        a = apps.setdefault((int(m[1]), m[2]), {"name": names.get(m[1], f"pid {m[1]}"), "util": 0.0, "vram": 0.0})
        if p.endswith("utilization percentage"):
            a["util"] = min(100.0, a["util"] + v)  # sum over the process's 3D engines, like Task Manager
        else:
            a["vram"] += v
    return adapters, apps


def nvidia_luid(adapters, mem_used_mib):
    """The adapter whose dedicated usage best matches nvidia-smi is the NVIDIA GPU."""
    if not adapters or mem_used_mib is None:
        return None
    return min(adapters, key=lambda k: abs(adapters[k] / MIB - mem_used_mib))


def connect(path=DB):
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, check_same_thread=False)
    db.executescript("""
        PRAGMA journal_mode=WAL;""" if path != ":memory:" else "")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS gpu(t REAL, temp REAL, util REAL, mem_used REAL, mem_total REAL, clock REAL);
        CREATE TABLE IF NOT EXISTS app(t REAL, pid INTEGER, name TEXT, util REAL, vram_mib REAL);
        CREATE INDEX IF NOT EXISTS gpu_t ON gpu(t);
        CREATE INDEX IF NOT EXISTS app_t ON app(t);
    """)
    return db


def store(db, t, gpu, adapters, apps):
    db.execute("INSERT INTO gpu VALUES (?,?,?,?,?,?)",
               (t, gpu.temp_c, gpu.util_pct, gpu.mem_used_mib, gpu.mem_total_mib, gpu.sm_clock_mhz))
    luid = nvidia_luid(adapters, gpu.mem_used_mib)
    # shortcut: only the NVIDIA GPU's per-app rows are kept; the Intel iGPU is ignored.
    db.executemany("INSERT INTO app VALUES (?,?,?,?,?)", [
        (t, pid, a["name"], a["util"], a["vram"] / MIB)
        for (pid, l), a in apps.items() if l == luid and (a["util"] >= 0.5 or a["vram"] >= 16 * MIB)])
    db.commit()


def game_sessions(results_dir=ROOT / "results"):
    """EXP-002 captures (newest first) from results/EXP-002-*.json."""
    out = []
    for p in sorted(Path(results_dir).glob("EXP-002-*.json"), reverse=True):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            s = d["raw"]["summary"]
            if "error" not in s:
                out.append({"utc": d["utc"], "process": d["raw"]["process"], "label": d["raw"]["label"], **s})
        except (OSError, ValueError, KeyError):
            continue  # a broken file must not break the dashboard
    return out


def measured_gains(sessions):
    """Per game: each option's median FPS vs the same game's 'native' captures. Measured only."""
    import statistics as st
    by = {}
    for s in sessions:
        by.setdefault(s["process"], {}).setdefault(s["label"], []).append(s)
    gains = []
    for proc, labels in by.items():
        native = labels.get("native")
        if not native:
            continue
        base = st.median(x["rendered_fps"] for x in native)
        for label, runs in labels.items():
            if label == "native":
                continue
            fps = st.median(x["rendered_fps"] for x in runs)
            shown = [x["displayed_fps"] for x in runs if x.get("displayed_fps")]
            gains.append({"process": proc, "label": label, "captures": len(runs), "native_fps": base,
                          "rendered_fps": fps, "rendered_x": round(fps / base, 2),
                          "displayed_x": round(st.median(shown) / base, 2) if shown else None})
    return gains


def summary(db, seconds, now=None, points=240, sessions=()):
    now = now or time.time()
    t0 = now - seconds
    step = max(INTERVAL_S, seconds / points)
    series = db.execute("""SELECT MIN(t), AVG(util), AVG(temp) FROM gpu WHERE t >= ?
                           GROUP BY CAST((t - ?) / ? AS INTEGER) ORDER BY 1""", (t0, t0, step)).fetchall()
    latest = db.execute("SELECT t, temp, util, mem_used, mem_total, clock FROM gpu ORDER BY t DESC LIMIT 1").fetchone()
    avg = db.execute("SELECT AVG(util), AVG(temp), MAX(temp), AVG(mem_used), COUNT(*) FROM gpu WHERE t >= ?",
                     (t0,)).fetchone()
    apps = db.execute("""SELECT name, AVG(util), MAX(util), AVG(vram_mib), MAX(vram_mib),
                                SUM(util >= 1) * ? / 60.0
                         FROM app WHERE t >= ? GROUP BY name ORDER BY SUM(util) DESC, MAX(vram_mib) DESC
                         LIMIT 30""", (INTERVAL_S, t0)).fetchall()
    return {
        "now": now, "seconds": seconds,
        "latest": dict(zip(["t", "temp", "util", "mem_used", "mem_total", "clock"], latest)) if latest else None,
        "average": dict(zip(["util", "temp", "temp_max", "mem_used", "samples"], avg)),
        "series": [{"t": t, "util": u, "temp": c} for t, u, c in series],
        "apps": [dict(zip(["name", "util_avg", "util_max", "vram_avg", "vram_max", "active_min"], r)) for r in apps],
        "sessions": list(sessions)[:20],
        "savings": measured_gains(sessions),  # only ever from measured captures
    }


def sample_forever(stop):
    db = connect()  # own connection: the web server reads through another one
    while not stop.is_set():
        ps = subprocess.Popen(["powershell", "-NoProfile", "-Command", PS_LOOP % INTERVAL_S],
                              stdout=subprocess.PIPE, text=True, creationflags=NO_WINDOW)
        try:
            for line in ps.stdout:
                if stop.is_set():
                    break
                try:
                    msg = json.loads(line)
                    adapters, apps = parse_counters(msg.get("c") or [], msg.get("p") or {})
                    store(db, time.time(), read_nvidia_smi(), adapters, apps)
                except Exception as e:  # one bad sample must not stop monitoring
                    print("sample skipped:", e)
        finally:
            ps.kill()
        stop.wait(INTERVAL_S)


def serve(port=17865, app=False):
    db = connect()
    lock = threading.Lock()
    page = (Path(__file__).parent / "monitor.html").read_bytes()
    last_seen = [time.time(), 0]  # time of last request, request count

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            last_seen[0], last_seen[1] = time.time(), last_seen[1] + 1
            url = urlparse(self.path)
            if url.path == "/":
                body, ctype = page, "text/html; charset=utf-8"
            elif url.path == "/api/summary":
                try:
                    seconds = float(parse_qs(url.query).get("seconds", ["3600"])[0])
                except ValueError:
                    self.send_error(400)
                    return
                with lock:
                    body = json.dumps(summary(db, max(60.0, min(seconds, 365 * 86400)),
                                              sessions=game_sessions())).encode()
                ctype = "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    stop = threading.Event()
    threading.Thread(target=sample_forever, args=(stop,), daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)  # localhost only
    url = f"http://127.0.0.1:{port}"
    print(f"MIRAGE monitor: {url}  (data: {DB})  Ctrl+C to stop")
    try:
        if app:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            open_app_window(url)
            # The page polls every 5 s; once it has been silent for 30 s the window is gone.
            # (Edge's launcher process can exit early, so it cannot tell us when the window closes.)
            while time.time() - last_seen[0] < (90 if last_seen[1] == 0 else 30):
                time.sleep(2)
        else:
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.shutdown() if app else None
        server.server_close()


def open_app_window(url):
    """Own window without browser chrome (Edge app mode, private profile under work/); falls back to a tab."""
    edge = next((p for p in (Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
                             Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")) if p.exists()), None)
    if edge is None:
        import webbrowser
        webbrowser.open(url)
        return
    subprocess.Popen([str(edge), f"--app={url}", f"--user-data-dir={DB.parent / 'monitor-window'}",
                      "--no-first-run", "--window-size=1100,860"])
