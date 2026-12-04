"""Record raw results with the environment they were measured in."""
import json
import platform
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def _cmd(args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=10, check=True,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
    except Exception:
        return None


def environment() -> dict:
    return {
        "git_commit": _cmd(["git", "rev-parse", "HEAD"]),
        "git_dirty": bool(_cmd(["git", "status", "--porcelain"])),
        "python": sys.version,
        "os": platform.platform(),
        "cpu": platform.processor(),
        "gpu": _cmd(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"]),
    }


def summarize(xs) -> dict:
    xs = sorted(xs)
    q1, med, q3 = statistics.quantiles(xs, n=4) if len(xs) > 1 else (xs[0],) * 3
    return {"n": len(xs), "min": xs[0], "q1": q1, "median": med, "q3": q3, "max": xs[-1]}


def record(experiment_id: str, raw: dict, out_dir="results") -> Path:
    """Write raw data plus environment to results/<id>-<utc timestamp>.json. Raw data is always kept."""
    now = datetime.now(timezone.utc)
    path = Path(out_dir) / f"{experiment_id}-{now:%Y%m%dT%H%M%SZ}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"experiment": experiment_id, "utc": now.isoformat(), "environment": environment(), "raw": raw}
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return path
