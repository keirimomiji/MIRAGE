"""Hardware safety guard for GPU experiments.

GPU workloads run as child processes so a hung GPU call can still be killed from here.
Nothing in this module changes clocks, power limits, voltages or driver settings: the only lever is
refusing to start a run, or killing it.
"""
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from enum import Enum

from .telemetry import Sample, read_nvidia_smi


@dataclass(frozen=True)
class Limits:
    reduce_temp_c: float = 75.0   # mark the run; no further run starts until the GPU cools
    abort_temp_c: float = 80.0
    start_below_c: float = 55.0   # a run only starts from a cool GPU
    max_mem_frac: float = 0.85    # of total VRAM, all processes included
    max_runtime_s: float = 120.0
    cooldown_timeout_s: float = 600.0
    poll_s: float = 1.0


class Action(Enum):
    OK = "ok"
    REDUCE = "reduce"
    ABORT = "abort"


def evaluate(sample, limits: Limits):
    """Return (Action, reason). Missing required telemetry is an abort, never a pass."""
    if sample is None or None in (sample.temp_c, sample.mem_used_mib, sample.mem_total_mib):
        return Action.ABORT, "required telemetry unavailable"
    if sample.temp_c >= limits.abort_temp_c:
        return Action.ABORT, f"temperature {sample.temp_c:.0f} C >= {limits.abort_temp_c:.0f} C"
    if sample.mem_used_mib >= limits.max_mem_frac * sample.mem_total_mib:
        return Action.ABORT, f"VRAM {sample.mem_used_mib:.0f}/{sample.mem_total_mib:.0f} MiB over budget"
    if sample.temp_c >= limits.reduce_temp_c:
        return Action.REDUCE, f"temperature {sample.temp_c:.0f} C >= {limits.reduce_temp_c:.0f} C"
    return Action.OK, ""


@dataclass
class RunResult:
    status: str                  # completed | aborted | refused
    reason: str = ""
    returncode: int = None
    duration_s: float = 0.0
    max_temp_c: float = None
    reduce_triggered: bool = False
    samples: list = field(default_factory=list)  # raw telemetry trace: dicts with t_s + Sample fields


class ApprovalError(RuntimeError):
    pass


def require_approval(experiment_id: str, summary: str, ask=input, interactive=None):
    """A person must type the experiment ID at an interactive terminal. Never automate this."""
    if interactive is None:
        interactive = sys.stdin.isatty()
    if not interactive:
        raise ApprovalError("GPU runs need a human at an interactive terminal")
    print(summary)
    if ask(f"Type {experiment_id} to approve this GPU run: ").strip() != experiment_id:
        raise ApprovalError("not approved")


def _read(telemetry):
    try:
        return telemetry()
    except Exception:  # timeout, driver error, nvidia-smi missing: all mean "no telemetry"
        return None


def _kill_tree(proc):
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        proc.kill()
    proc.wait(timeout=10)


def run_guarded(cmd, limits: Limits = Limits(), telemetry=read_nvidia_smi,
                clock=time.monotonic, sleep=time.sleep) -> RunResult:
    # Wait for a cool, healthy GPU before starting.
    deadline = clock() + limits.cooldown_timeout_s
    while True:
        s = _read(telemetry)
        action, reason = evaluate(s, limits)
        if action is Action.ABORT:
            return RunResult("refused", reason)
        if s.temp_c <= limits.start_below_c:
            break
        if clock() > deadline:
            return RunResult("refused", f"GPU did not cool below {limits.start_below_c:.0f} C")
        sleep(limits.poll_s)

    result = RunResult("completed")
    start = clock()
    proc = subprocess.Popen(cmd)
    try:
        while proc.poll() is None:
            elapsed = clock() - start
            if elapsed > limits.max_runtime_s:
                result.status, result.reason = "aborted", f"timeout after {limits.max_runtime_s:.0f} s"
                break
            s = _read(telemetry)
            if s is not None:
                result.samples.append({"t_s": round(elapsed, 3), **asdict(s)})
                if s.temp_c is not None:
                    result.max_temp_c = max(result.max_temp_c or s.temp_c, s.temp_c)
            action, reason = evaluate(s, limits)
            if action is Action.ABORT:
                result.status, result.reason = "aborted", reason
                break
            if action is Action.REDUCE:
                result.reduce_triggered = True
            sleep(limits.poll_s)
    finally:  # also runs on Ctrl+C: emergency cancellation
        if proc.poll() is None:
            _kill_tree(proc)
    result.returncode = proc.returncode
    result.duration_s = clock() - start
    return result
