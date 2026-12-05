# Experiment registry

One row per experiment, added **before** it runs. Never delete rows; mark them abandoned instead.

| ID | Title | Division | Status | GPU-intensive | Approved by | Result | Doc |
|---|---|---|---|---|---|---|---|
| EXP-000 | Read-only telemetry capability check | Infra | done | no | n/a | power/energy counters unsupported | [failure-log](failure-log.md#f-001) |
| EXP-001 | NTC vs BC7 on RTX 4060 8 GB | Graphics | done — abandoned | yes | owner, 2026-12-04 (Gate 0; H1 run approved at terminal) | **H1 fails**: NTC below BCn quality at every bitrate ≤ 14 bpp ([F-006](failure-log.md#f-006)) | [EXP-001](experiments/EXP-001-ntc-8gb.md) |
