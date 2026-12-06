# Experiment registry

One row per experiment, added **before** it runs. Never delete rows; mark them abandoned instead.

| ID | Title | Division | Status | GPU-intensive | Approved by | Result | Doc |
|---|---|---|---|---|---|---|---|
| EXP-000 | Read-only telemetry capability check | Infra | done | no | n/a | power/energy counters unsupported | [failure-log](failure-log.md#f-001) |
| EXP-002 | Existing FPS options in Fortnite & War Thunder on RTX 4060 | Graphics | design | game (owner-run) | owner, 2026-12-05 | — | [EXP-002](experiments/EXP-002-game-fps-options.md) |
| EXP-003 | Freeing VRAM for War Thunder without image change (iGPU offload / closing apps) | Graphics | design | game (owner-run) | owner, 2026-12-06 | — | [EXP-003](experiments/EXP-003-vram-headroom.md) |
| EXP-004 | War Thunder VRAM cost table; overflow signal check (VRAM fitter) | Graphics | design | game (owner-run) | owner, 2026-12-06 | — | [EXP-004](experiments/EXP-004-war-thunder-vram-cost-table.md) |
| EXP-001 | NTC vs BC7 on RTX 4060 8 GB | Graphics | done — abandoned | yes | owner, 2026-12-04 (Gate 0; H1 run approved at terminal) | **H1 fails**: NTC below BCn quality at every bitrate ≤ 14 bpp ([F-006](failure-log.md#f-006)) | [EXP-001](experiments/EXP-001-ntc-8gb.md) |
