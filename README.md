![MIRAGE](docs/images/banner.jpg)

# MIRAGE

**MIRAGE is an open research project about getting more out of affordable graphics cards.** It tests
techniques that promise lower video-memory use, faster rendering or less energy per job (for games,
scientific computing and AI) and measures them honestly on a mid-range GPU against the best tools
that already exist.

What it does today:

- **Measures before it claims.** Each experiment is written down with its hypothesis and pass/fail
  criteria *before* it runs; failures are published too.
- **Protects the hardware.** GPU workloads run under a guard that stops them at 80 °C, on lost telemetry,
  over a VRAM budget or on timeout — and never changes clocks, voltages or power limits.
- **Shows where your GPU goes.** A read-only monitor app shows temperature, load, video memory and
  per-game / per-application GPU use over time.
- **Plays fair with games.** No injection, no game modification, no anti-cheat workarounds.

First experiment: does NVIDIA's neural texture compression actually save video memory on an 8 GB
RTX 4060 at the same image quality as standard BC7 textures, and what does it cost per frame?
([EXP-001](docs/experiments/EXP-001-ntc-8gb.md))

**First result (negative):** on NVIDIA's sample materials, neural texture compression could not match
standard BC7 quality within half the memory at any tested setting, so MIRAGE is not pursuing it
([F-006](docs/failure-log.md#f-006)).

**Status:** EXP-001 complete; choosing the next experiment. Start with the
[feasibility report](docs/phase0-feasibility-report.md). Test machine: RTX 4060 8 GB, Intel UHD 770,
Windows 11.

## Layout

```
CONTRIBUTING.md           project rules: safety, integrity, ethics
docs/research/            survey of existing work, ranked candidate experiments
docs/experiments/         one pre-registered file per experiment (12-section template)
docs/registry.md          experiment registry
docs/failure-log.md       negative results; never deleted
docs/roadmap.md           phases and human approval gates
mirage/                   safety guard, telemetry, result recorder (stdlib only)
tests/                    CPU-only tests with simulated telemetry
results/                  raw JSON results with recorded environment
```

## Use

```powershell
py -m unittest discover -s tests       # CPU-only
py -m mirage telemetry                 # read-only GPU check
py -m mirage monitor                   # read-only dashboard: http://127.0.0.1:17865
py -m mirage fps aces.exe --label native   # record a game's frame times (needs admin or Performance Log Users)
py -m mirage run EXP-001 -- <command>  # guarded GPU run; asks a human to type the experiment ID
```

The guard waits for the GPU to be below 55 °C before starting, flags the run at 75 °C, kills it at
80 °C, on lost telemetry, above 85% VRAM or after 120 s. It never changes clocks, power or driver settings.

## Monitor

`py -m mirage monitor` (use `.venv\Scripts\python.exe` or `py`) samples every 5 s and serves a local
dashboard: current GPU temperature, load, VRAM and clock; load and temperature over time; and a table of
applications and games with average/peak GPU load, VRAM and active minutes. Data come only from Windows
performance counters and `nvidia-smi` — no access to game processes — and are kept in `work/monitor.db`.
The **Savings** panel shows only measured experiment results; today it correctly shows none.

## Licence

Not chosen yet.
