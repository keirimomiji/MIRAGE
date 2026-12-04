# Roadmap

Each gate needs a human decision. Dates are not promised.

## Phase 0 — research and feasibility (done, awaiting review)

Survey, ranking, EXP-001 design, safety + benchmark harness (CPU-tested), read-only telemetry check.
Output: [phase0-feasibility-report.md](phase0-feasibility-report.md).

**Gate 0:** human approves (or changes) EXP-001 and the toolchain installs.

## Phase 1 — EXP-001 CPU side (no intensive GPU)

1. Install Compressonator CLI and `flip-evaluator`; pin versions.
2. Encode the material set to BC7/BC4/BC5; compute sizes and ꟻLIP/PSNR against the sources (CPU decode).
3. Build the RTXNTC tools; confirm whether NTC compression runs on the GPU. If yes, that step needs Gate 1.

**Gate 1:** human approves the first guarded GPU run (NTC compression and the renderer sample).

## Phase 2 — EXP-001 GPU side

Guarded, attended runs per the EXP-001 methodology. Write sections 9–12. Continue / revise / abandon per
the pre-registered decision rule.

## Monitor app (owner request, 2026-12-04)

Done: read-only standalone monitor (`MIRAGE Monitor.cmd` / `py -m mirage monitor --app`) with current
GPU state, history, and per-application load/VRAM averages. Savings panel shows measured results only.
Next, pending owner decisions: per-game FPS and frame times via PresentMon/ETW (needs admin or the
*Performance Log Users* group); a single-file `.exe` build for other people (PyInstaller, build-time only).
Pipeline interception: see survey §9 — Vulkan explicit layer in research apps only; no injection.

## Later, only if evidence supports it

- Buy an external power meter before any energy claim (F-001).
- If NTC pays off: end-to-end VRAM-constrained scene study.
- If MIRAGE Compute continues: pick one workload with a measured bottleneck on 8 GB (e.g. local LLM
  inference with offload) and compare only against the best existing tools.
