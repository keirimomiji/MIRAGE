"""GPU telemetry. Read-only: nothing here changes any GPU setting."""
import subprocess
from dataclasses import dataclass
from typing import Optional

FIELDS = "temperature.gpu,memory.used,memory.total,utilization.gpu,clocks.sm,power.draw"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # no console flash when run from pythonw


@dataclass(frozen=True)
class Sample:
    temp_c: Optional[float]
    mem_used_mib: Optional[float]
    mem_total_mib: Optional[float]
    util_pct: Optional[float]
    sm_clock_mhz: Optional[float]
    power_w: Optional[float]  # None on the MIRAGE 4060: NVML reports Not Supported (failure-log F-001)


def _num(field: str) -> Optional[float]:
    try:
        return float(field.strip())
    except ValueError:  # "[N/A]", "[Not Supported]"
        return None


def parse_smi(line: str) -> Sample:
    parts = line.split(",")
    if len(parts) != 6:
        raise ValueError(f"unexpected nvidia-smi output: {line!r}")
    return Sample(*map(_num, parts))


def read_nvidia_smi(gpu_index: int = 0, timeout_s: float = 5.0) -> Sample:
    out = subprocess.run(
        ["nvidia-smi", f"--id={gpu_index}", f"--query-gpu={FIELDS}", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=timeout_s, check=True, creationflags=NO_WINDOW,
    ).stdout
    return parse_smi(out.strip().splitlines()[0])


class SimulatedTelemetry:
    """Returns scripted samples in order, then repeats the last. An Exception in the script is raised."""

    def __init__(self, script):
        self._script = list(script)
        self._i = 0

    def __call__(self) -> Sample:
        item = self._script[min(self._i, len(self._script) - 1)]
        self._i += 1
        if isinstance(item, Exception):
            raise item
        return item
