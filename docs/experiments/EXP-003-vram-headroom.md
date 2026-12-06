# EXP-003 — Freeing VRAM for the game without changing its image: does it reduce stutter?

Status: **design** (pre-registered 2026-12-06; no data yet)
Created: 2026-12-06 · Approved by: owner ("lower VRAM usage as much as possible while keeping the same
quality", 2026-12-06) · Game: War Thunder (DX12, owner's settings, ray tracing on)

## 1. Research question

On this PC (RTX 4060 8 GB + Intel UHD 770), how much NVIDIA VRAM can be freed for War Thunder **without
changing any game setting**, by closing background applications or moving them to the Intel iGPU
(Windows per-app graphics preference)? Does that reduce on-screen stutter with ray tracing on?

## 2. Existing work

Windows *Settings → System → Display → Graphics* per-app GPU preference (documented OS feature); closing
background apps (common advice, rarely measured); game texture-quality settings (change the image, so
excluded here). Measurement: PresentMon. Background VRAM measured by the MIRAGE monitor on 2026-12-05
(24 h averages, NVIDIA GPU): web browser ~1.2 GiB, desktop compositor (dwm) ~0.9, a 3D editor ~0.7,
a clip recorder ~0.56, GPU vendor overlay ~0.16, chat and game-launcher apps ~0.2 — about 2.9 GiB besides
the game and the desktop. War Thunder itself: 4.7 GiB average, 5.0 GiB peak. **[measured]**

No novelty claimed: this is a per-PC measurement of an existing OS feature, which also uses the
mission's "heterogeneous GPU" idea in the one form that is cheap: putting background apps on the iGPU.

## 3. Hypotheses (fixed before data)

Conditions: **A** = background apps as usual; **B** = the same apps moved to the iGPU or closed.
Many PCs have no iGPU (e.g. Intel "F" CPUs, many AMD desktop CPUs, iGPU disabled in firmware), so a
general tool cannot rely on one. B therefore has two variants, both measured on this PC:
**B1** = move to the iGPU (only where one exists); **B2** = close the apps or turn off their hardware
acceleration (works on every PC; costs CPU time instead).

- **H1 (memory):** B frees ≥ 1.5 GiB of NVIDIA dedicated memory (adapter total, same scene) vs A.
- **H2 (stutter):** with ray tracing on, B lowers the median `displayed_p99_ms` (99th-percentile time a
  frame stays on screen) by ≥ 10% vs A. Falsified if < 10%.
- **H3 (no free lunch claimed):** average displayed FPS differs by < 3% between A and B. A larger rise is
  reported, not assumed.

If H1 holds and H2 fails, the game was not VRAM-limited in this scene; that is a valid result.

## 4. Method

- Scene: War Thunder test drive or the built-in benchmark, same vehicle/map/route. No live matches.
- 3 captures × 60 s per condition, alternating A B1 B2 A B1 B2 A B1 B2; restart the scene between captures.
  `py -m mirage fps aces.exe --seconds 60 --label A` (admin terminal; PresentMon needs it).
- VRAM: MIRAGE monitor adapter total and per-app rows during each capture.
- Report medians of the three captures and the per-capture values.

## 5. Configuration

Game version, all graphics settings (copy of `config.blk`, read-only), driver, Windows build, display
refresh rate, which apps were moved or closed in B, and how.

## 6. Baseline

Condition A: the owner's normal desktop with the same game settings.

## 7. Proposed improvement

Condition B. Moving an app to the iGPU is a reversible Windows setting; MIRAGE does not change it without
the owner's approval and records exactly what was changed.

## 8. Quality

Game image: identical by construction (no game setting changes). Costs on the other side are reported:
apps on the iGPU may play video less smoothly or use more CPU; noted per app.

## 9–12

Pending.

## Limitations (before data)

- With DLSS Frame Generation on, PresentMon labels generated frames as rendered (review R-02). This
  experiment uses only **displayed** metrics, which count every shown frame and are not affected.
- An app on the iGPU still has its window composited on the NVIDIA GPU (cross-adapter copy), so some
  VRAM remains in use; H1 measures the net effect.
- Gains depend on how close the scene is to 8 GB; another map may differ.
- One PC, one driver, one game version.
