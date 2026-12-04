# MIRAGE Phase 0 — critical feasibility report

Date: 2026-12-04 · Status: **awaiting human review. No GPU-intensive work has been run.**

## 1. Bottom line

MIRAGE is worth pursuing **only in a narrower form than the mission statement describes.**

- As an *invention programme* to make a 4060 "substantially" faster through new algorithms in the areas
  listed (upscaling, temporal reuse, GEMM/attention kernels, heterogeneous GPUs), it is **not realistic**.
  Every one of those areas has a mature incumbent built by vendor teams with far more hardware, data and
  staff: DLSS/FSR/XeSS, cuBLAS/CUTLASS, FlashAttention. The survey found no gap there that one person on one
  mid-range GPU can credibly close.
- As a *measurement-first research project* — independent, reproducible, quality-matched measurements of
  existing techniques on budget hardware, published with raw data and negative results — it is **feasible
  and useful.** Vendor and press numbers for 8 GB cards are thin, often secondhand, and rarely
  quality-matched. That is a real gap, if a modest one.
- **Energy efficiency cannot be studied on this machine yet.** The RTX 4060 here reports power and energy
  as *Not Supported* through NVML and nvidia-smi (measured, failure-log F-001). Until an external meter is
  available, MIRAGE must make no energy claims.

## 2. What was done

| Item | Where |
|---|---|
| Literature/technology survey (NTC, GPUOpen, FlashAttention, CUTLASS, AlphaEvolve, AutoKernel, Kernel Tuner, upscalers, multi-adapter) | [research/survey.md](research/survey.md) |
| Ranked candidate experiments (8) | [research/experiment-ranking.md](research/experiment-ranking.md) |
| Pre-registered design for the strongest experiment | [experiments/EXP-001-ntc-8gb.md](experiments/EXP-001-ntc-8gb.md) |
| Experiment registry, failure log (3 entries), roadmap, template | [registry.md](registry.md), [failure-log.md](failure-log.md), [roadmap.md](roadmap.md) |
| Project rules | `CONTRIBUTING.md` |
| Safety guard + result recorder, stdlib only, ~200 lines | `mirage/` |
| 17 CPU-only tests with simulated telemetry, all passing | `tests/` |
| Read-only telemetry check, and the guard run with real telemetry around a CPU-only child | passed |

## 3. Measured facts about the machine

- RTX 4060 8 GB, driver 610.88. Idle: 45 °C, ~1.9 GB VRAM already used by the desktop.
- Available telemetry: temperature, memory, utilisation, SM clock. **Unavailable: power, energy.**
- NVML slowdown/shutdown thresholds: 95/100 °C. MIRAGE's 75/80 °C limits leave a wide margin.
- No CUDA toolkit or CMake installed; Python 3.14 via `py`.

## 4. Strongest initial experiment: EXP-001

> On a desktop RTX 4060 (8 GB), how much texture memory does RTX NTC *Inference on Sample* save relative to
> BC7 at matched image quality, and what does it cost in GPU frame time at 1080p?

- **H1:** at matched ꟻLIP, NTC needs ≤ 50% of BC7's bytes. **H2:** added GPU time ≤ 1.0 ms/frame median.
- Decision rule fixed in advance: both hold → continue; H2 fails → try Inference on Feedback or report
  "not affordable on 4060"; H1 fails → abandon the NTC line.
- **Honest framing:** this is a replication and characterisation. Third-party laptop-4060 data
  (0.70–0.85 ms, secondhand) suggests H2 will probably hold. The value is independent, quality-matched
  desktop data and reusable measurement infrastructure, not novelty.
- Why it beats the alternatives: directly targets the 8 GB ceiling, uses an official SDK, has strong
  baselines, needs no game modification, runs in bounded attended sessions.

## 5. Approaches recommended against (with reasons)

| Approach | Recommendation | Reason |
|---|---|---|
| Own upscaler / temporal reuse | Abandon | DLSS/FSR/XeSS dominate; generated frames are not native performance |
| iGPU + dGPU split rendering | Deprioritise | UHD 770 ≈ 5% of the 4060's FP32 [estimate]; PCIe x8 copies; abandoned by industry since 2015 |
| Beating cuBLAS/FlashAttention on standard shapes | Abandon | No realistic gap on Ada |
| LLM kernel search (AutoKernel/OpenEvolve style) | Blocked | Requires executing unreviewed AI kernels; crowded field; reward-hacking risk |
| Energy via clock/power tuning (Kernel Tuner "going green") | Blocked | Clock changes forbidden; no power telemetry |

## 6. Risks and uncertainties

- Several numbers in the survey are secondhand press coverage; primary sources should be read before
  they are cited in any result.
- The NTC SDK may require a preview Agility SDK or specific driver features; build effort is uncertain.
- NTC compression itself may run on the GPU (CUDA), which makes even "preparation" a guarded GPU step.
- The safety guard cannot throttle an external process; at 75 °C it flags the run and blocks the next run
  until the GPU cools below 55 °C, and kills at 80 °C. Workloads are bounded to 120 s by default.
- The guard is only as good as `nvidia-smi`'s temperature reading; a frozen or stale sensor would not be
  detected unless the call fails.
- Interactive approval stops scripted runs, but a person can still approve carelessly.
- No licence has been chosen for the repository; without one it is not legally open source.

## 7. Decisions needed from you (Gate 0)

1. Accept the narrowed scope (measurement-first), or say otherwise.
2. Approve, change or reject EXP-001 as the first experiment.
3. Approve installing: VS 2022 C++ build tools, CMake, CUDA Toolkit, Compressonator CLI, PresentMon,
   `flip-evaluator`, and cloning RTXNTC (not vendored).
4. Choose a repository licence (MIT or Apache-2.0 are the usual choices).
5. Optional: a plug-in power meter if energy is to stay in scope.

Nothing GPU-intensive will run until items 2–3 are approved.
