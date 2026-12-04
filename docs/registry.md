# Experiment registry

One row per experiment, added **before** it runs. Never delete rows; mark them abandoned instead.

| ID | Title | Division | Status | GPU-intensive | Approved by | Result | Doc |
|---|---|---|---|---|---|---|---|
| EXP-000 | Read-only telemetry capability check | Infra | done | no | n/a | power/energy counters unsupported | [failure-log](failure-log.md#f-001) |
| EXP-001 | NTC vs BC7 on RTX 4060 8 GB | Graphics | approved (Gate 0; GPU runs await Gate 1) | yes | owner, 2026-12-04 (Gate 0) | BCn baseline measured; NTC side blocked (F-004) | [EXP-001](experiments/EXP-001-ntc-8gb.md) |
