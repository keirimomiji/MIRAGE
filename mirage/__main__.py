"""py -m mirage telemetry            read-only GPU check
   py -m mirage fps GAME.exe [--seconds N] [--label TEXT]
                                     read-only frame-time capture of a running game (PresentMon)
   py -m mirage monitor [--app]      read-only GPU/app usage dashboard at http://127.0.0.1:17865
                                     (--app: own window; monitor stops when it is closed)
   py -m mirage run EXP-ID [--timeout S] -- CMD...
                                     guarded, human-approved GPU run (records results/);
                                     --timeout 1-3600 s replaces the 120 s default"""
import sys
from dataclasses import asdict

from . import bench, safety, telemetry


def main(argv):
    if argv[:1] == ["telemetry"]:
        s = safety._read(telemetry.read_nvidia_smi)
        action, reason = safety.evaluate(s, safety.Limits())
        print(asdict(s) if s else "telemetry unavailable")
        print(action.value, reason)
        return 0 if action is safety.Action.OK else 1
    if argv[:1] == ["fps"] and len(argv) >= 2:
        return record_fps(argv[1], argv[2:])
    if argv[:1] == ["monitor"]:
        from .monitor import serve
        serve(app="--app" in argv)
        return 0
    if len(argv) >= 4 and argv[0] == "run" and "--" in argv[2:]:
        sep = argv.index("--", 2)
        exp, opts, cmd = argv[1], argv[2:sep], argv[sep + 1:]
        limits = safety.Limits()
        if opts:  # only "--timeout SECONDS" is accepted, bounded so a run can never be unbounded
            if len(opts) != 2 or opts[0] != "--timeout" or not opts[1].isdigit() or not 1 <= int(opts[1]) <= 3600:
                print("usage: py -m mirage run EXP-ID [--timeout 1-3600] -- CMD...")
                return 2
            limits = safety.Limits(max_runtime_s=float(opts[1]))
        if not cmd:
            print(__doc__)
            return 2
        try:
            safety.require_approval(exp, f"{exp}: {' '.join(cmd)}\nLimits: {limits}")
        except safety.ApprovalError as e:
            print(f"Not approved ({e}). Nothing was run. To try again, rerun the command and type {exp} exactly.")
            return 1
        result = safety.run_guarded(cmd, limits)
        status = result.status
        if status == "completed" and result.returncode != 0:
            status = f"failed (the command exited with code {result.returncode})"
        print(f"{status} {result.reason} max_temp={result.max_temp_c} -> "
              f"{bench.record(exp, {'cmd': cmd, 'limits': asdict(limits), 'run': asdict(result)})}")
        return 0 if result.status == "completed" and result.returncode == 0 else 1
    print(__doc__)
    return 2


def record_fps(process, opts):
    """py -m mirage fps GAME.exe [--seconds N] [--label TEXT] -- read-only frame-time capture."""
    from datetime import datetime, timezone
    from pathlib import Path
    from . import fps
    o = dict(zip(opts[::2], opts[1::2]))
    seconds = int(o.get("--seconds", "60")) if o.get("--seconds", "60").isdigit() else 0
    if not 5 <= seconds <= 600 or set(o) - {"--seconds", "--label"}:
        print("usage: py -m mirage fps GAME.exe [--seconds 5-600] [--label TEXT]")
        return 2
    label = o.get("--label", "unlabelled")
    print(f"Recording {process} for {seconds} s ({label}). Keep playing the test scene...")
    try:
        text, rows = fps.capture(process, seconds)
    except RuntimeError as e:
        print(f"Could not record: {e}")
        print("PresentMon needs 'Run as administrator', or your account in the 'Performance Log Users' group.")
        return 1
    s = fps.summarize_frames(rows)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw = fps.save_raw(text, Path("results") / "exp002" / f"{stamp}.csv.gz")
    path = bench.record("EXP-002", {"process": process, "label": label, "seconds": seconds,
                                    "raw_frames": raw.as_posix(), "summary": s})
    if "error" in s:
        print(f"No usable frames ({s['error']}). Is {process} running and in the foreground?")
        return 1
    print(f"Rendered FPS {s['rendered_fps']}  |  1% low {s['one_percent_low_fps']}  |  "
          f"shown on screen {s['displayed_fps']}  |  bottleneck: {s['bottleneck']} "
          f"(GPU busy {s['gpu_busy_share']})\nFrame types: {s['frame_types']}\nSaved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
