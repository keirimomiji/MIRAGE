# Failure and negative-findings log

Negative results are results. Never delete entries.

## F-001

**2026-12-04 — NVML power and energy counters unavailable on the RTX 4060.**
`nvidia-smi --query-gpu=power.draw,power.draw.average,power.draw.instant` → `[N/A]`;
`nvmlDeviceGetPowerUsage` and `nvmlDeviceGetTotalEnergyConsumption` → `Not Supported` (driver 610.88,
Windows 11). Temperature, memory, utilisation and clocks are available.
**Consequence:** no GPU energy measurement on this machine. All "energy per workload" goals are blocked
until an external meter exists (wall-plug meter = whole-system only; a PCIe-level sensor such as
PowerSensor3 for GPU-only). Do not substitute TDP or utilisation-based estimates for measurements.
Possible follow-up: reinstall the driver and re-check; check whether HWiNFO shows board power and where it
reads it from.

## F-002

**2026-12-04 — Kernel Tuner energy-aware tuning excluded.** Its published energy gains come mainly from
clock-frequency tuning, which MIRAGE safety rules forbid, and it needs power telemetry (F-001).
Parameter-only tuning remains allowed.

## F-006

**2026-12-05 — EXP-001 H1 fails: NTC does not match BCn quality within half the memory.** On the three
SDK sample materials, at 2–14 bpp with default settings (SDK v0.10.1 beta, RTX 4060, WSL2), NTC's ꟻLIP
stayed 1.2–4.9× worse than maximum-quality BCn (1.2–2.4× at 14 bpp). NTC is far smaller (0.9–8 MiB vs 18.7–21.3 MiB) but at
visibly lower quality. Pipeline verified against `ntc-cli`'s own PSNR. Pre-registered consequence:
NTC line abandoned for MIRAGE. Details: [EXP-001](experiments/EXP-001-ntc-8gb.md).

## F-005

**2026-12-04 — Normal-map metric artefact in the first BCn baseline run.** ꟻLIP/PSNR were computed on the
raw RGB of normal maps. The SDK's source normals are not unit length (mean 0.91, 5th percentile 0.78), so
the BC5 layout, which rebuilds Z as a unit vector, scored 2–8× worse on ꟻLIP even where its angular error
was lower. Fixed by scoring unit vectors (EXP-001 amendment A1); the first run's file is kept as a raw
record. Lesson: check what a metric measures on each channel type before comparing codecs.

## F-004

**2026-12-04 — Windows Smart App Control blocks the NTC SDK tools.** SAC is *On* on the MIRAGE PC. It
blocks both our MSVC build of RTXNTC (`ntc-cli`, `ntc-renderer`, …; built cleanly, 281/281) and NVIDIA's
official prebuilt v0.10.1b binaries (SHA-256 verified, **not Authenticode-signed**): "An Application
Control policy has blocked this file". Signed tools (Compressonator, Python, Edge) run.
**Consequence:** EXP-001's NTC side cannot run natively until the owner decides. Options: (a) owner turns
SAC off — Windows cannot turn it back on without a reset, Defender stays on; (b) build `ntc-cli` under
WSL2/Linux, where CUDA works through the Windows driver — enough for H1 (memory/quality), **not** H2
(Windows Vulkan frame timing); (c) pause the NTC line. A self-signed certificate does not satisfy SAC.

## F-003

**2026-12-04 — LLM-driven kernel search (AutoKernel, OpenEvolve) excluded for now.** The method
executes many unreviewed AI-generated GPU kernels; MIRAGE forbids that. Per-kernel human review removes
the method's throughput.
