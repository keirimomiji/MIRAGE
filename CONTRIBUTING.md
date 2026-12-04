# Contributing to MIRAGE

These rules apply to everyone who works on MIRAGE. If a rule conflicts with a convenience, the rule wins.

## Current phase

**Phase 1 — EXP-001 preparation.** Gate 0 approved 2026-12-04 (measurement-first scope, EXP-001,
toolchain installs). **Gate 1 is not approved:** no GPU workload — including NTC compression on the GPU
and the renderer sample — may run until the project owner approves it.
External sources (SDK clones, tools) live in `external/` (git-ignored) and are never committed.

## Scientific integrity

- Work as a critical research engineer. Do not exaggerate feasibility, novelty or significance.
- Survey existing work (`docs/research/survey.md`) before implementing anything that claims to be new.
  Never call something novel without evidence.
- Compare against the strongest existing implementation (cuBLAS, CUTLASS, FlashAttention, vendor SDKs),
  never against a strawman.
- Label every number as **measured**, **published (source)** or **target/hypothetical**.
- Record failed and negative experiments in `docs/failure-log.md`. Never delete them.
- Never change a benchmark, its inputs or its success criteria after seeing results. If the design must
  change, write a new experiment version and say why.
- Generated/interpolated frames are not native rendering performance. Report them separately or not at all.
- Any loss of numerical accuracy or visual quality must be measured and reported next to the speed result.
- Recommend abandoning an approach when evidence says it is unproductive.

## Hardware safety (overrides performance)

- Never modify GPU voltage, clocks, power limits, fan curves, firmware or driver protections.
  This includes `nvidia-smi -pl/-lgc/-ac`, `nvmlDeviceSet*`, Afterburner-style tools, and Kernel Tuner's
  clock-frequency tuning.
- Never disable thermal throttling, TDR or OS watchdogs.
- GPU workloads run only as **subprocesses under `mirage.safety.run_guarded`**: reduce at 75 °C, abort at
  80 °C, abort if required telemetry is unavailable, abort above the VRAM budget, hard timeout.
- Every GPU run needs **explicit approval by a person at an interactive terminal** (`require_approval`).
  Never script around it, fake a TTY, or pipe the approval in.
- Start with simulated telemetry and CPU-only tests. Never run unattended stress tests.
- Never execute machine-generated GPU kernels (CUDA, HLSL, Triton, …) that a person has not reviewed.

## Compatibility and ethics

- No anti-cheat circumvention, DLL injection into protected games, protected game memory access,
  game executable modification, or custom kernel drivers.
- Only documented APIs and officially supported integrations (vendor SDKs, engine plugins, mod APIs the
  developer endorses). Experiments run in controlled research applications first.
- Never claim anti-cheat compatibility without verification.

## Method

Every experiment gets a file in `docs/experiments/` from `TEMPLATE.md` (12 sections) and a row in
`docs/registry.md`, **before** it runs. Raw results go to `results/` as JSON with the environment
recorded by `mirage.bench.record`.

## Engineering

- Prefer existing reliable open-source components. Check licences before vendoring or redistributing
  anything (`docs/research/survey.md` lists known licences).
- Python ≥ 3.10, standard library only unless a dependency clearly pays for itself.
- Tests: `py -m unittest discover -s tests` must pass and must stay CPU-only.
- Windows: run Python as `py` (the `python` alias is the Microsoft Store stub).
- Keep it small. No speculative features, no framework for experiments that do not exist yet.
- Commits carry no personal data: use a GitHub noreply address.
