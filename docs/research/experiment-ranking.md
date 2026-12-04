# Candidate experiment ranking (Phase 0)

Scores 1 (poor) – 5 (good). "Fit" = runs safely and meaningfully on an RTX 4060 8 GB with the MIRAGE
safety rules. "Novelty" is deliberately harsh: replication and characterisation score 1–2.
Evidence for each row is in [survey.md](survey.md).

| ID | Candidate | Feasibility | Novelty | Measurable benefit | Fit (4060, safety) | Relevance to mission | Verdict |
|---|---|---|---|---|---|---|---|
| C1 | **NTC vs BC7 on a desktop 8 GB card: memory saved at matched quality, frame-time cost** | 4 | 2 | 4 | 5 | 5 | **Select as EXP-001** |
| C2 | Local LLM inference on 8 GB: quantisation × partial CPU offload trade-off (llama.cpp) | 5 | 1 | 3 | 4 | 4 | Backup; well covered by community data |
| C3 | Kernel Tuner parameter tuning of one memory-bound kernel vs torch.compile/Triton | 4 | 1 | 1 | 4 | 2 | Low value |
| C4 | iGPU post-processing offload via DX12 multi-adapter | 2 | 1 | 1 | 4 | 2 | Deprioritise: ceiling of a few % |
| C5 | LLM-driven kernel search (AutoKernel / OpenEvolve) | 1 | 1 | 2 | 1 | 3 | Blocked: unreviewed kernels forbidden |
| C6 | Energy per workload via clock/power tuning | 1 | 1 | 4 | 1 | 4 | Blocked: clocks forbidden, no power telemetry |
| C7 | Own temporal upscaler / frame reuse | 2 | 1 | 1 | 3 | 3 | Abandon: DLSS/FSR/XeSS dominate |
| C8 | Energy per workload measured with an external wall meter (no tuning) | 4 | 1 | 3 | 5 | 4 | Enabler; buy a meter if Compute continues |

## Why C1

- Directly targets the 8 GB VRAM ceiling, the most common practical limit for budget GPUs.
- Uses an officially supported SDK; no game modification; bounded runs.
- Strong, well-defined baselines exist (BC7 with mature encoders; NTC Inference on Load).
- The gap is real but small: independent desktop 8 GB data with quality matching. It is a
  **replication and characterisation**, not an invention. That is the honest starting point.
- It produces infrastructure (quality metrics, frame-time capture, guarded runs) reusable by later
  graphics experiments.

## Why not the others first

- C2 is easy and relevant but adds little that llama.cpp users have not already measured.
- C5/C6 conflict with the safety rules; the rules stay.
- C4/C7 have low ceilings or unbeatable incumbents.
