# Independent technical review of MIRAGE

Date: 2026-12-05 · Scope: all tracked source code, documentation, results and the experiment designs at
commit `b1635a4`, plus advice given to the owner during EXP-002 preparation (not in the repository).
Reviewer's brief: challenge, not agree. No primary implementation was changed and no GPU workload was run.
New evidence produced for this review is CPU-only and reproducible:
[`experiments/review/equal_memory_bound.py`](../../experiments/review/equal_memory_bound.py).

Severity: **critical** = a published conclusion or a pre-registered measurement is wrong or will be wrong;
**major** = a rule of the brief is not met, or a claim is stronger than its evidence; **minor** = a
correction that does not change a conclusion; **informational** = checked and found sound.

## Summary

| Severity | Count | Headline |
|---|---|---|
| Critical | 2 | EXP-001's "abandon NTC" does not follow from its data (R-01); EXP-002's recorder will count DLSS-generated frames as rendered frames (R-02) |
| Major | 7 | Owner advice beyond evidence; bottleneck classifier; guard does not "reduce"; no quality metric in EXP-002; licences; power N/A unconfirmed; low novelty of the proposed tuner |
| Minor | 12 | Citation venue, wording, stale docs, metric definitions, convergence |
| Informational | 9 | Verified items |

**Recommendation: revise** (details at the end).

---

## Critical

### R-01 — EXP-001's recommendation "abandon the NTC line" is not supported by its own data

**Claim (EXP-001 §12, F-006, README):** H1 fails, therefore abandon NTC for MIRAGE.

**What H1 actually tested:** whether NTC can match the quality of *full-resolution, maximum-quality BCn*
(28–32 bits/texel) using ≤ 50% of its bytes. That is a test of NTC as a *lossless replacement* for BC7,
an operating point NVIDIA's own documentation does not target ("35–40 dB … sufficient",
`docs/SettingsAndQuality.md` in the SDK). The H1 verdict itself is valid under its pre-registered rule.

**What H1 did not test:** the decision an 8 GB card actually faces. When textures do not fit, engines
drop the top mip level ("texture quality: medium", which the owner's War Thunder uses). The fair question
is therefore *equal memory*: NTC vs BCn at reduced resolution.

**New evidence (CPU only, this review):** downsample each source map, upsample it back, score it with
EXP-001's own metric. No BC compression is applied, so this is the *best case* for reduced-resolution
BCn; real BCn at that size is worse.

| Material | NTC 6 bpp (3.57 MiB) ꟻLIP | Uncompressed 1024² → 2048² ꟻLIP (BCn would be 4.67 MiB) | NTC 2 bpp (0.91 MiB) ꟻLIP | Uncompressed 512² ꟻLIP (BCn would be 1.17 MiB) |
|---|---|---|---|---|
| MetalPlates013 | **0.0238** | 0.0309 | **0.0384** | 0.0510 |
| PavingStones070 | **0.0485** | 0.0615 | **0.0811** | 0.1035 |
| Tiles135D | **0.0324** | 0.0491 | **0.0535** | 0.0873 |

On all three materials, NTC at *less* memory beats even uncompressed textures at the next-lower
resolution, so it beats reduced-resolution BCn at that memory. That is the opposite of "abandon".

**Limits of this check:** bilinear magnification is the worst case for low resolution. Surfaces seen at a
distance are minified, so mip 0 is rarely sampled and the deficit shrinks. ꟻLIP on data channels is
a proxy (R-13). This is a reviewer's bound, not a pre-registered result.

**Correction:** keep F-006 as written for H1 (do not edit criteria after the fact). Change the
recommendation from *abandon* to *revise*, and register a new version **EXP-001b** (below) that compares
NTC against the best BCn configuration *at equal bytes* and measures H2 (frame-time cost), which
now matters. Until then, README and F-006 should say "NTC cannot replace maximum-quality BC7 at half
the memory", not that the line is abandoned.

### R-02 — `mirage fps` will count DLSS Frame Generation frames as rendered frames

**Code:** `mirage/fps.py::summarize_frames` treats every row whose `FrameType` is `Application` (or
blank) as rendered.

**Evidence:** PresentMon only labels generated frames when the frame-generation component emits
Intel's `PresentFrameType`/`FlipFrameType` ETW events. The labels compiled into the installed
`PresentMon-2.6.0-x64.exe` are only **"Intel XeSS-FG"** and **"AMD AFMF"** (string scan of the binary,
this review). Release notes for 2.3 likewise name only XeFG and AFMF. An upstream commit "Adding frame
type of DLSS as well (#676)" exists, but its label is not in the 2.6.0 binary. Driver-level Smooth
Motion is not covered either.

**Consequence:** with DLSS FG on, `rendered_fps` ≈ displayed FPS (≈ 2× the real rate), `gpu_busy_share`
and the bottleneck class are computed over a mix of real and generated presents, and **EXP-002 H3
("rendered FPS changes ≤ 5%") cannot be tested**. This breaks the project's own rule that
generated frames are not native performance. It matters now: the owner's War Thunder runs with DLSS FG on.

**Correction:**
1. Before any EXP-002 hypothesis, run a validation capture (proposed **EXP-002a**): same scene with
   FG off and on. If the FG-on capture shows no non-`Application` frames, the labelling gap is confirmed.
2. Use an independent rendered-rate source where the game provides Reflex/PC-latency markers:
   PresentMon's simulation-start intervals (`MsBetweenSimulationStart`) instead of `MsBetweenAppStart`.
   Or use NVIDIA FrameView, which documents DLSS-FG support (check its licence for redistribution).
3. Until validated: report H3 as *not measurable*, and have `summarize_frames` refuse to label
   `rendered_fps` when the capture's settings say FG is on.

---

## Major

### R-03 — Advice given to the owner about War Thunder went beyond the evidence

These statements were made in conversation on 2026-12-05 and are not in the repository, but they shaped
the owner's expectations:

| Statement | Problem | Status |
|---|---|---|
| "War Thunder is GPU-limited" | Based on `nvidia-smi utilization.gpu` 95–98%. That counter is the share of time *any* kernel runs, not saturation. With DLSS FG and Reflex on, it does not show which side limits the frame rate | plausible, **not demonstrated** |
| "90 FPS shown ≈ 45 real" | Assumes the in-game counter includes generated frames. No source was found either way | **unverified** |
| "Ray tracing is almost certainly the biggest cost" | The owner reports RT off; the config file shows RT options set but cannot show whether they are active | **unsupported; withdraw** |
| "DLSS Performance ≈ 1.3–1.6×" | No source given; DLSS is already on (Quality), so the remaining gain is Quality → Performance only | **hypothesis, unsourced** |

**Correction:** tell the owner these are hypotheses. Settle them with EXP-002a (FG off/on, known-bound
scenes) before recommending settings.

### R-04 — The bottleneck classifier misreads capped or paced frames as "CPU-bound"

`fps.py` classifies by the median `MsGPUBusy / frame time`: ≥ 0.90 GPU, ≤ 0.70 CPU. Any frame cap,
V-sync/VRR limit, Reflex pacing or present-queue wait lowers that share without the CPU being the limit,
so those scenes would be called "CPU-bound". The thresholds were not validated.
**Correction:** classify with both sides: GPU-bound if GPU busy ≈ frame time; CPU-bound if CPU busy
≈ frame time; otherwise "paced/capped". Validate on scenes with a known limit (very low resolution
forces CPU-bound; maximum resolution and settings force GPU-bound) before H2 uses it.

### R-05 — The guard does not "reduce" at 75 °C; game sessions have no guard at all

The brief says "reduce workloads at 75 °C". `safety.run_guarded` only sets `reduce_triggered` and keeps
running until 80 °C. The feasibility report discloses this, but it is a deviation from a safety rule, not
a detail. EXP-002 runs the game outside any guard, and the monitor shows temperature with no alert.
Context: normal gaming stays within the GPU's own protections (NVML slowdown 95 °C). The 75/80 °C limits
are project limits, so the risk is low, but the rule as written is not implemented.
**Correction:** make GPU jobs chunked (the NTC script already loops per item). At 75 °C, the guard
should stop the job at the next chunk boundary (e.g. a stop file the script checks), or kill
non-chunked jobs. Add a visible 75/80 °C alert to the monitor for owner-run game sessions.

### R-06 — EXP-002 does not pre-register a quality metric

Upscaling and frame generation trade quality for speed. The brief requires quality loss to be
*measured*. EXP-002 §8 offers only visual comparison.
**Correction:** for each setting, capture the same replay frame and compute ꟻLIP against a fixed
reference (native resolution with the best anti-aliasing the game offers). State explicitly that
temporal artefacts (ghosting, frame-generation interpolation errors) are not captured by single frames.
Report them as *not measured* rather than imply parity.

### R-07 — Licensing: no repository licence; banner of unknown provenance

- Without a licence the repository is not open source, contrary to the mission. This was flagged in
  Phase 0 and is still open.
- `docs/images/banner.jpg` shows a character from a commercial game franchise. Its artist and licence
  are not recorded. Publishing third-party artwork without permission is a copyright risk, and it
  would also block a permissive licence for the repository's assets.

**Correction:** choose a code licence (MIT or Apache-2.0) and a docs licence (e.g. CC BY 4.0). Replace
the banner with owned or openly licensed art, or record the artist's permission.

### R-08 — F-001 (no power telemetry) rests on one tool family

Desktop GeForce cards normally report board power through NVML. F-001 checked only NVML and
`nvidia-smi` on one driver. The whole energy half of the mission is blocked on this finding.
**Correction:** cross-check with an independent reader (e.g. HWiNFO's GPU sensors) and after a clean
driver reinstall, as F-001 itself suggests. Until then, keep "no energy claims" and plan a wall meter.

### R-09 — The proposed "settings tuner" has low novelty, and "double FPS" is already met by FG

- Per-PC settings recommendation exists: the NVIDIA app's game optimisation, plus in-game auto-detect.
- Frame caps exist: in-game limiters, NVIDIA Control Panel max frame rate, RTSS.
- Per-app GPU monitoring exists: Task Manager, the NVIDIA overlay, HWiNFO, CapFrameX.
- The owner's game already shows ~2× frames through DLSS FG. Further "doubling" of *displayed*
  frames is only possible with multi-frame generation, which needs RTX 50 hardware. A large gain in
  *rendered* frames from external software alone is not realistic.

**Correction:** if MIRAGE builds a tuner, it must be compared against the NVIDIA app's optimal
settings as the baseline, and framed as a measurement aid, not as a new optimisation. Do not promise
doubling.

---

## Minor

| ID | Finding | Correction |
|---|---|---|
| R-10 | Survey cites Fujieda & Harada, *Neural Texture Block Compression*, as **EGSR 2024**. It appeared at the Eurographics **MAM 2024** workshop (DOI 10.2312/mam.20241178). Its abstract's saving figure differs between arXiv v2 (~70%) and the EG version (~45%) | Fix venue; quote the publisher version |
| R-11 | F-006 says NTC is at "visibly lower quality". No visibility test was done; ꟻLIP at 14 bpp is 0.019–0.030 | Say "measurably lower (ꟻLIP 1.2–2.4× higher)" |
| R-12 | EXP-001 §12 places NTC 6 bpp in NVIDIA's 35–40 dB "sufficient" band. PavingStones at 6 bpp: albedo 32.0 dB, normal 28.7 dB (below); MetalPlates and Tiles are mostly within or above | Qualify per material |
| R-13 | The material score is an unweighted mean of ꟻLIP over data channels (normals, roughness, AO, displacement). ꟻLIP models colour perception, not shading. Normals dominate the score | Add a shaded evaluation (render both codecs, ꟻLIP on frames) in EXP-001b |
| R-14 | NTC training was not converged at the 100 000-step default (PSNR still rising ~0.1 dB per 10 k steps). Saved images use FP8 weights (0.14 dB below INT8 on PavingStones 6 bpp) | Record as limitations; EXP-001b may test more steps |
| R-15 | Survey calls AutoKernel's "vs PyTorch eager" a weak baseline. The paper also compares with `torch.compile` (wins on most kernels; matmul still below cuBLAS) | Report fairly |
| R-16 | `one_percent_low_fps` = 1000 / 99th-percentile frame time. Tools such as CapFrameX define "1% low" differently (mean of the slowest 1%) | Rename to `p99_fps`, or document the definition |
| R-17 | The monitor sums a process's 3D-engine utilisations (comment: "like Task Manager"). Task Manager is believed to show the busiest engine, not the sum; unverified either way | Verify; use the max if so |
| R-18 | `measured_gains.displayed_x` divides an option's *displayed* FPS by native *rendered* FPS | Fine only if native has no FG; document or compare like with like |
| R-19 | Stale docs: CONTRIBUTING says Gate 1 is not approved (H1 has run); the feasibility report's test count and toolchain state are out of date; roadmap still lists Phase 1 as pending | Update the status lines |
| R-20 | Guard: a frozen sensor is not detected (disclosed). WSL kill was tested with CPU `sleep` only, not with in-flight CUDA work | Test kill with a small CUDA job under the guard |
| R-21 | The monitor (HTTP server, SQLite, app window, heartbeat) duplicates existing tools. The brief warns against elaborate GUIs in Phase 0. It was owner-requested | Freeze new features until an experiment needs them |

---

## Informational (checked and sound)

| ID | Check | Result |
|---|---|---|
| I-1 | Does Compressonator's `-Quality` matter for BC4/BC5? (EXP-001 claims "highest quality" for all) | Re-encoded PavingStones roughness (BC4) and normal XY (BC5) at `-Quality 1.0`: bit-identical PSNR/ꟻLIP to the baseline's default. The claim holds |
| I-2 | EXP-001 tables vs result JSON | Spot-checked: ꟻLIP ratios 1.2–4.9× and 1.2–2.4× at 14 bpp; 43% bytes at 14 bpp. All match |
| I-3 | Scoring pipeline vs `ntc-cli` | PSNR agreement within ~0.5 dB confirmed in the NTC logs |
| I-4 | H1 rule code (`ntc_h1.py`) | Median-of-three, both layouts and completeness check implemented as pre-registered |
| I-5 | BC size arithmetic (`bytes_with_mips`) | Correct, including 4×4 minimum blocks |
| I-6 | Normal metric amendment A1 | Made after the BCn baseline and before NTC data; direction-only scoring is appropriate; disclosed in F-005 |
| I-7 | Hardware figures in the survey | RTX 4060 (AD107, 24 SMs, 128-bit, 272 GB/s, 24 MB L2, PCIe 4.0 x8) correct; UHD 770 ≈ 32 EU × 16 FLOP × 1.55 GHz ≈ 0.8 TFLOPS, ≈ 5% of the 4060 |
| I-8 | Safety guard logic and tests | Missing telemetry aborts; timeout bounded (≤ 3600 s); tree-kill in `finally`; interactive approval cannot be piped. H1 ran at max 66 °C |
| I-9 | Privacy | No personal names, e-mail addresses or machine names in tracked files; single noreply author in history |

---

## Citation verification

| Survey claim | Verified against | Verdict |
|---|---|---|
| Vaidyanathan et al., *Random-Access Neural Compression of Material Textures*, SIGGRAPH 2023 | ACM TOG 42(4) | correct |
| NTC "up to 96% VRAM" (beta demo) | Tom's Hardware article | correct as secondary; an NVIDIA demo figure, not independent |
| Laptop RTX 4060, Inference on Sample 1080p +0.70–0.85 ms; RTX 5060 +0.60–0.70 ms | Tom's Hardware benchmark via mezha.ua and PBX Science | consistent across secondary reports; primary table not read; scene is NVIDIA's simple sample |
| Fujieda & Harada, NTBC, EGSR 2024 | Eurographics DL, arXiv 2407.09543 | **venue wrong** (MAM 2024), R-10 |
| AlphaEvolve: 23% kernel, ~1% Gemini training time; up to 32.5% FlashAttention | DeepMind blog, May 2025 | correct; vendor-reported, not reproduced |
| AutoKernel, arXiv 2603.21331, ~90 s/iteration, Triton and CUDA C++ | arXiv | correct; see R-15 for baseline framing |
| Astra, arXiv 2509.07506 | arXiv, NeurIPS 2025 DL4Code workshop | correct |
| FlashAttention-4, arXiv 2603.05451, Blackwell | arXiv | correct |
| Schoonhoven et al., *Going green*, arXiv 2211.07260: A100 GEMM −27.5% speed for +50.9% energy efficiency | arXiv, PMBS 2022 slides | correct (CLBlast GEMM) |
| FSR SDK MIT | GPUOpen | correct for the SDK and samples; **the ML (Redstone/FSR 4) components ship largely as binaries with limited source**. The survey's "MIT-licensed SDK" should say so |
| NVIDIA Smooth Motion on RTX 40, press +33–44% | PC Gamer (up to 44%), Tom's Hardware, TweakTown | correct; early single-outlet tests |
| PresentMon frame-type support | GitHub releases and source; local binary | XeFG and AFMF only in 2.6.0, R-02 |
| NVIDIA RTX SDKs licence: no redistribution except object code in an app | NVIDIA RTX SDKs licence PDF | consistent; NTC's own bundled licence file should be the reference |

---

## Alternative and corrected experiments

1. **EXP-001b: NTC vs BCn at equal memory** (new version, pre-registered; CPU + one guarded GPU step).
   - Pre-registered rule: on the median material, NTC "wins" at a budget if its ꟻLIP is lower than the
     best BCn configuration at ≤ the same bytes. Budgets: ~1, ~2, ~4.7 MiB per 2048² material.
   - Real BC encoding of reduced-resolution mips (1024², 512²), plus low-bitrate layouts (BC1 albedo,
     BC5 normal, BC4 packed scalars).
   - Add a shaded evaluation from rendered frames, near and far camera.
   - If NTC wins, run H2 (frame-time cost of Inference on Sample). This needs Windows Vulkan, so it
     depends on the Smart App Control decision (F-004).
2. **EXP-002a: instrument validation** before EXP-002's hypotheses. Same replay or benchmark scene:
   - FG off vs on: does PresentMon separate generated frames? (R-02)
   - Forced CPU-bound (lowest resolution) vs forced GPU-bound (highest settings): do the classifier's
     labels match? (R-04)
   - Does the in-game FPS counter match PresentMon's displayed or rendered rate? (R-03)
3. **EXP-003 candidate: VRAM pressure on 8 GB in the owner's games.** Measure stutter (p99 frame time)
   and per-process dedicated VRAM across texture-quality settings. War Thunder was measured at ~7.0 of
   8 GB. This links the texture-memory research to the actual games, with no game modification.
4. **Energy, once a wall meter exists:** whole-system energy per minute of gameplay, frame cap at the
   display refresh rate vs uncapped, with measured latency. Cheap, legitimate, directly on the "power
   draw" goal, and with no quality cost for frames above refresh.
5. **Compute (C2):** llama.cpp quantisation × CPU offload on 8 GB. Measurement only; strong existing
   baselines.

---

## Recommendation: **revise**

- **Do not abandon the project.** The measurement-first framing is sound, the safety and integrity
  machinery works, and its one completed result was executed honestly and reproducibly.
- **Revise EXP-001's conclusion** (R-01): "NTC cannot replace max-quality BC7 at half the memory" is
  supported; "abandon NTC" is not. The equal-memory evidence points the other way, and it is the
  question that matters on 8 GB cards. Run EXP-001b.
- **Fix EXP-002's instrument before using it** (R-02, R-04). With DLSS FG on, the current recorder would
  publish generated frames as rendered performance, the error the project was set up to prevent.
- **Reset expectations with the owner** (R-03, R-09). External software will not double rendered FPS.
  The owner's displayed FPS is already roughly doubled by DLSS FG. MIRAGE's honest value is measured,
  quality-matched evidence and VRAM/energy studies, not a new optimiser.
- **Close the licence gaps** (R-07) before inviting contributors.
