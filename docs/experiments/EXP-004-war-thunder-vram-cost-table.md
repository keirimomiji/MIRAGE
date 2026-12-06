# EXP-004 — War Thunder VRAM cost table, and validating the overflow signal

Status: **design** (pre-registered 2026-12-06; no data yet)
Created: 2026-12-06 · Approved by: owner ("yes design the vram fitter", 2026-12-06)
Feeds: [VRAM fitter design](../design/vram-fitter.md) §3 and §4

## 1. Research questions

0. Does a game's **shared** GPU memory (Windows counter) rise when it overflows the card's VRAM, so that
   it can serve as an overflow signal without admin rights?
1. For War Thunder on an RTX 4060 8 GB: how much VRAM does each graphics setting cost, and how much image
   quality does lowering it cost?

## 2. Existing work

Engines' internal texture-streaming budgets; DXGI's per-process video-memory budget (visible only inside the
game); per-game VRAM estimates in some options menus (not War Thunder's, as far as checked). Settings
guides from the press report FPS, rarely VRAM, almost never measured quality. No novelty claimed.

## 3. Hypotheses (fixed before data)

- **H0 (signal):** in a configuration that overflows 8 GB (ray tracing on, textures at maximum, plus
  background apps), the game's shared GPU memory on the NVIDIA adapter rises by ≥ 256 MiB above its
  value in a configuration that fits. Falsified if it rises less: the fitter then uses the
  adapter-total rule only.
- **H1 (cost table is worth having):** at least one setting change frees ≥ 500 MiB with ΔꟻLIP ≤ 0.01 against
  the owner's current settings. Falsified if none does: then the fitter has no cheap step to offer beyond
  background apps.

## 4. Method

- Owner-run, game closed between changes (the fitter applies edits the same way).
- Scene: test drive, fixed vehicle and map, spawn point, camera untouched for the screenshot; then a
  fixed 60 s drive for VRAM.
- Per setting, one step down from the owner's current value, all else unchanged:
  - **VRAM:** War Thunder's dedicated and shared usage, and the adapter total, at 60 s. Monitor
    counters, 5 s samples; median of the last 30 s.
  - **Quality:** the game's own screenshot key with PNG output (`screenshotAsJpeg:b=no`), spawn view.
    ꟻLIP (LDR) against the current-settings screenshot, same code as EXP-001.
- Repeat the reference (current settings) at the start, middle and end to measure run-to-run noise.
  ΔꟻLIP and ΔVRAM smaller than that noise are reported as "no measurable difference".
- Settings in scope (from `config.blk`): texture quality, shadow quality, RT shadows / AO / reflections /
  GI / water reflections, water quality, effects quality, draw-distance multipliers (objects, grass),
  panorama resolution, anisotropy, SSAO, SSR, cloud quality.

## 5. Configuration

Game version; full `config.blk` per step (copy); driver; background apps open; resolution 2560×1440;
DLSS Quality + frame generation as the owner plays (they affect VRAM and are recorded, not changed).

## 6. Baseline

The owner's current settings (2026-12-05 copy).

## 7. Proposed improvement

The ranked table itself: settings ordered by MiB saved per 0.01 ꟻLIP.

## 8. Quality

ꟻLIP on a single static view. Limits: one view does not cover every map; ray-tracing and shadow changes
can be view-dependent; temporal effects (shimmer, ghosting) are not captured. All stated in the result.

## 9–12

Pending.

## Safety and fair play

The game is played normally by the owner; settings are changed only while it is closed, through the
same file its options menu writes. No game memory, executable or anti-cheat interaction. Temperatures from
the monitor; stop at 80 °C.

## Limitations (before data)

- One PC; VRAM costs on a 6 GB or 4 GB card may differ, which is why the fitter verifies on the player's PC.
- Settings may interact (e.g. ray tracing and texture memory); one-at-a-time steps miss interactions. The
  fitter's verify step is the safeguard.
- Whether Gaijin's anti-cheat or launcher objects to external edits of `config.blk` is **not verified**;
  checking their terms is part of this experiment before any automated edit.
