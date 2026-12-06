"""Per-game frame timing with PresentMon (Windows event tracing).

Read-only: PresentMon observes Windows' own present events and never touches the game process, its
memory or its files, so it is safe with anti-cheat. Needs administrator rights or membership in the
Windows 'Performance Log Users' group.
"""
import csv
import gzip
import io
import statistics
import subprocess
from collections import Counter
from pathlib import Path

from .telemetry import NO_WINDOW

PRESENTMON = Path(r"D:\Tools\PresentMon\PresentMon-2.6.0-x64.exe")
GPU_BOUND, CPU_BOUND = 0.9, 0.7  # median GPU-busy share of frame time (pre-registered in EXP-002)


def capture(process_name, seconds):
    """Record `seconds` of frames from one process. Returns (CSV text, rows)."""
    out = subprocess.run(
        [str(PRESENTMON), "--process_name", process_name, "--timed", str(seconds), "--terminate_after_timed",
         "--output_stdout", "--no_console_stats", "--track_frame_type",
         "--stop_existing_session", "--session_name", "MIRAGE"],
        capture_output=True, text=True, timeout=seconds + 60, creationflags=NO_WINDOW)
    if out.returncode != 0:
        lines = [l.strip() for l in out.stderr.splitlines()]
        err = next((l for l in lines if l.startswith("error:")), lines[-1] if lines else "")
        raise RuntimeError(err or f"PresentMon exited with code {out.returncode}")
    return out.stdout, list(csv.DictReader(io.StringIO(out.stdout)))


def _num(row, key):
    try:
        return float(row[key])
    except (KeyError, TypeError, ValueError):  # missing column or 'NA'
        return None


def _median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def summarize_frames(rows):
    types = Counter(r.get("FrameType") or "Application" for r in rows)
    rendered = [r for r in rows if (r.get("FrameType") or "Application") == "Application"]
    ft = [(r, t) for r in rendered if (t := _num(r, "MsBetweenAppStart")) and t > 0]
    if not ft:
        return {"frames": len(rows), "frame_types": dict(types), "error": "no rendered frames with timing"}
    times = sorted(t for _, t in ft)
    seconds = sum(times) / 1000
    shares = [g / t for r, t in ft if (g := _num(r, "MsGPUBusy")) is not None]
    gpu_share = _median(shares)
    displayed = [d for r in rows if (d := _num(r, "DisplayedTime")) and d > 0]
    return {
        "frames": len(rows),
        "frame_types": dict(types),
        "seconds": round(seconds, 2),
        "rendered_fps": round(len(times) / seconds, 1),
        "one_percent_low_fps": round(1000 / times[min(len(times) - 1, int(len(times) * 0.99))], 1),
        "median_frame_ms": round(statistics.median(times), 2),
        "displayed_fps": round(len(displayed) / (sum(displayed) / 1000), 1) if displayed else None,
        # stutter on screen: valid with any frame generation, since every shown frame counts (EXP-003)
        "displayed_p99_ms": round(sorted(displayed)[min(len(displayed) - 1, int(len(displayed) * 0.99))], 2)
                            if displayed else None,
        "gpu_busy_share": round(gpu_share, 3) if gpu_share is not None else None,
        "bottleneck": None if gpu_share is None else
                      "GPU" if gpu_share >= GPU_BOUND else "CPU" if gpu_share <= CPU_BOUND else "mixed",
        "pc_latency_ms": _median(_num(r, "MsPCLatency") for r in rendered),
        "input_to_photon_ms": _median(_num(r, "MsAllInputToPhotonLatency") for r in rendered),
    }


def save_raw(csv_text, path):
    """Raw frames are always kept (gzip CSV) next to the summary."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        f.write(csv_text)
    return path
