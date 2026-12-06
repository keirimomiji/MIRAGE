# Design: autonomous VRAM fitter

Status: **design** (2026-12-06) · Owner request: "autonomous at reducing VRAM bloat, eventually without
recommending anything"
Goal: on a PC whose graphics card runs out of video memory, keep each game inside its VRAM with the
smallest measured loss of image quality, automatically.

## 1. What it can and cannot change

| Lever | Autonomous? | Why |
|---|---|---|
| A game's own settings file (the one its options menu writes), while the game is **closed** | yes, per supported game | Same effect as the player using the menu. No code, memory or executable of the game is touched |
| Windows per-app GPU preference for background apps (moves them to an iGPU, **only if one exists**) | yes | Documented OS setting; reversible; takes effect when that app restarts |
| Hardware acceleration switches of background apps | no (v1) | Each app stores them differently; a wrong edit can break the app |
| Closing or suspending background apps | **never** | Can lose the user's unsaved work |
| Anything inside a running game (memory, shaders, DLLs, layers) | **never** | Anti-cheat; project rules |
| GPU clocks, voltage, power, driver protections | **never** | Hardware-safety rules |

So "autonomous" means: **it acts on its own, but only through reversible settings, and only for games it
has a measured profile for.** Unknown games get monitoring only.

## 2. Loop

```
observe (every 5 s, existing monitor sampler)
  └─ game running? → record its dedicated VRAM, its shared (system-RAM) GPU memory, adapter total
detect pressure (per session)
  └─ spill: game's shared GPU memory rises > 256 MiB above its first-minute level, or
     adapter dedicated ≥ 95% of physical VRAM for > 30 s
act (only after the game exits)
  1. background apps on the NVIDIA GPU → iGPU preference (if an iGPU exists)       no quality cost
  2. game settings: apply the next step from the game's cost table (cheapest quality per MiB saved)
verify (next session)
  └─ pressure gone → keep, stop; still there → next step; no improvement → roll that step back
```

Rules inside the loop:

- **One change per session**, so every change is verified on its own.
- **Never edit a settings file while the game runs**: games rewrite it on exit, and the edit would be lost.
- **The player wins.** If the player changes a setting the fitter set, the fitter stops touching that
  setting for that game.
- **Quality floor.** Changes stop at a fixed quality-loss budget (default: summed ΔꟻLIP ≤ 0.05 from the
  player's original settings; a number to be calibrated in EXP-004, not yet justified).
- **Undo.** Every original file is backed up before the first change (`backup/<game>/<timestamp>`); one
  action restores everything.
- **Log.** Every observation, decision and change is written to a local log, so the "savings" screen shows
  measured results only.

## 3. Pressure signal (to be validated)

Windows reports, per process and per GPU, **dedicated** (on the card) and **shared** (system RAM used as
GPU memory) usage: `\GPU Process Memory(*)\Dedicated Usage` and `…\Shared Usage`. Both are readable
without admin rights (checked 2026-12-06). **Assumption:** when a game overflows VRAM, its shared
usage on the NVIDIA adapter rises. This is the core of the design and is **not yet verified**; EXP-004
step 0 tests it. If it fails, fall back to the adapter-total rule only.

Stutter (PresentMon `displayed_p99_ms`) is the better outcome measure but needs admin rights, so it is
used in the experiments, not in the autonomous loop.

## 4. Cost tables: where the "cheapest quality per MiB" comes from

The fitter cannot measure image quality on the player's PC without capturing the game's screen, so each
supported game ships a **cost table** measured once per game version:

| Setting change | ΔVRAM (MiB, measured) | ΔꟻLIP vs player's reference (measured) | MiB per 0.01 ꟻLIP |
|---|---|---|---|
| e.g. RT reflections medium → off | … | … | … |

Measured in EXP-004 on this PC; the VRAM numbers may differ on other cards, which the verify step catches.

## 5. Per-game adapters

One small module per game: where the settings file is, how to read and write it, the names of its
settings and their order from cheap to expensive. v1: **War Thunder** (`config.blk`, plain text, read
2026-12-05). Then Fortnite (`GameUserSettings.ini`). A game is added only after its file format is
checked and its anti-cheat position on settings-file edits is checked (**not assumed**).

## 6. Distribution

One `.exe` (PyInstaller) running as a normal user, no admin, no driver, no service. A public build needs a
code-signing certificate (Smart App Control, F-004). On first run the player switches the fitter on per
game: an autonomous tool that edits files on someone's PC must be turned on by its owner once.

## 7. Honest expectations

- It prevents VRAM *overflow* stutter. It does not raise FPS on a game that already fits in VRAM.
- Its quality cost is lowest-available, not zero, once background-app headroom is used up.
- Novelty is low to moderate: engines manage texture budgets internally, and the NVIDIA app tunes
  settings for FPS. A VRAM-budget-first, measured, reversible controller across games is the contribution.

## 8. Build order

1. EXP-004 step 0: validate the spill signal (§3).
2. EXP-004: War Thunder cost table.
3. Observe + detect in the monitor (read-only; no changes yet).
4. Act + verify + undo for War Thunder, behind the per-game switch.
5. EXP-005: does the closed loop remove spill with less quality loss than the game's next-lower preset?
6. `.exe` packaging.
