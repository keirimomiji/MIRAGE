# EXP-002 — Which existing options raise FPS on an RTX 4060, and at what cost?

Status: **design** (pre-registered 2026-12-05; no game data yet)
Created: 2026-12-05 · Approved by: owner ("let's get to work", 2026-12-05) · Games: Fortnite, War Thunder

## 1. Research question

On this PC (RTX 4060 8 GB), in Fortnite and War Thunder, how much do the options that already exist —
in-game upscaling (DLSS/FSR/TSR), frame generation (in-game DLSS FG, driver Smooth Motion) and
quality presets — raise **rendered** and **displayed** frame rate, at what latency cost, and can a
short frame-time capture tell in advance which option will help?

Owner's goal is "double FPS". This experiment measures how close existing options get; it does not
assume it is reachable.

## 2. Existing work and competitors

NVIDIA app optimal settings; NVIDIA Smooth Motion (driver frame generation for RTX 40; press tests
+33–44%); Lossless Scaling (paid, capture-based frame generation); in-game DLSS/FSR/TSR; PresentMon,
FrameView, CapFrameX for measurement. MIRAGE's possible contribution is **measured, per-PC
before/after evidence and bottleneck diagnosis**, not a new rendering technique. See survey §2 and §9.

## 3. Hypotheses (fixed before data)

Bottleneck class from a 60 s capture: median GPU-busy share of frame time ≥ 0.90 → *GPU-bound*;
≤ 0.70 → *CPU-bound*; otherwise *mixed* (`mirage.fps`, constants `GPU_BOUND`, `CPU_BOUND`).

- **H1:** in a GPU-bound scene, the game's upscaler at its "Performance" mode raises median rendered
  FPS by ≥ 1.5× over native. Falsified if < 1.5× in either game.
- **H2:** in a CPU-bound scene, the same change raises median rendered FPS by < 1.15× — i.e. the
  bottleneck class predicts whether upscaling helps. Falsified if ≥ 1.15×.
- **H3:** frame generation (in-game DLSS FG where offered, else Smooth Motion) raises displayed FPS by
  ≥ 1.6× while rendered FPS changes by ≤ 5%, and adds latency. Falsified if displayed < 1.6×.
- **Goal check (not a hypothesis):** best combination's displayed FPS ÷ native — reported as measured,
  with rendered and generated frames separated.

## 4. Method

- Repeatable scenes only: Fortnite **replay** playback (same replay, same camera path, same start
  time); War Thunder **built-in benchmark** mission or a fixed test-drive route. No live matches.
- Each setting: 3 captures × 60 s (`py -m mirage fps GAME.exe --seconds 60 --label SETTING`),
  alternating settings (A B A B A B). Restart the scene between captures.
- Report medians of the three captures; rendered FPS, 1% low, displayed FPS, GPU-busy share,
  PC latency / input-to-photon latency where PresentMon provides them.
- Settings tested per game: native (no upscaler, no frame gen) · upscaler Quality · upscaler
  Performance · frame generation (+ upscaler Performance) — exact names recorded per game.

## 5. Configuration

Recorded per capture by `mirage.bench.record` (commit, driver, GPU). Also record by hand: game version,
resolution, display refresh rate, V-sync/frame cap **off**, Reflex setting, graphics preset.

## 6. Baseline

Native rendering at the same preset and resolution, measured the same way.

## 7. Proposed improvement

None invented: the candidates are existing switches. MIRAGE's contribution is the measurement and the
bottleneck-based recommendation (H2).

## 8. Quality

Upscaling and frame generation trade image quality and latency. Quality: same-frame screenshots from
the replay per setting (visual comparison; no reference-free metric is pre-registered). Latency as above.

## 9–12

Pending.

## Safety and fair play

- PresentMon only reads Windows event traces; no injection, no game file or memory access, no
  anti-cheat interaction. Live matches are not used.
- The game is the GPU workload and is started by the owner. MIRAGE does not run GPU work here; the
  monitor app shows temperature, and the owner stops if it exceeds 80 °C.
- PresentMon needs administrator rights or the *Performance Log Users* group (owner's decision).

## Known limitations (before data)

- Frame generation done by the driver (Smooth Motion) may not appear as separate frames in PresentMon's
  traces; then displayed FPS cannot be measured this way and H3 is reported as *not measurable*.
- One PC, one CPU, one driver; results do not generalise to other hardware.
- Game patches change performance; game versions are recorded and results are dated.
