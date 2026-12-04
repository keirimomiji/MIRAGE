# EXP-001 — Neural texture compression vs BC7 on a desktop RTX 4060 (8 GB)

Status: **approved (Gate 0)** — CPU-side preparation only; GPU runs need Gate 1.
**Blocked:** Smart App Control prevents the NTC tools from running ([F-004](../failure-log.md#f-004)).
Created: 2026-12-04 · Gate 0 approved by: project owner, in chat, 2026-12-04 (scope narrowed to
measurement-first; EXP-001 design and toolchain installs approved)

## 1. Research question

On a desktop RTX 4060 (8 GB), how much texture memory does RTX NTC *Inference on Sample* save relative to
BC7 at matched image quality, and what does it cost in GPU frame time at 1920×1080?

## 2. Existing literature and competing implementations

See [survey §1](../research/survey.md#1-neural-texture-compression-mirage-graphics-memory).
Vaidyanathan et al. 2023 (NTC); NVIDIA RTXNTC SDK; AMD Neural Texture Block Compression (EGSR 2024);
BC7 encoders (Compressonator, bc7enc_rdo, NVTT). Prior 4060 data: laptop only, 0.70–0.85 ms/frame
at 1080p *(secondary)*. This experiment is a **replication and characterisation**; it claims no novelty.

## 3. Falsifiable hypotheses (fixed before any measurement)

- **H1 (memory):** At matched quality, NTC uses ≤ 50% of the BC7 texture memory for the same material set.
  *Matched quality* = mean ꟻLIP of NTC ≤ mean ꟻLIP of BC7 (high-quality encoder setting), per material,
  on the reconstructed full-resolution channels.
  Falsified if NTC needs > 50% of BC7's bytes to reach BC7's ꟻLIP on the median material.
- **H2 (cost):** Inference on Sample adds ≤ 1.0 ms median GPU frame time over the BCn-transcoded path
  in the SDK renderer sample at 1920×1080, same scene and camera path.
  Falsified if the median added time over 5 runs is > 1.0 ms.

1.0 ms is 6% of a 60 FPS frame budget; above that the trade is hard to justify on a mid-range card.

## 4. Methodology

1. Build the RTXNTC SDK tools and renderer sample from the official repository at a pinned commit.
2. Material set: the SDK's sample materials (licence permitting) — no hand-picked favourites; all are used.
3. For each material: compress with NTC at the SDK's documented bitrate presets; encode BC7 (and BC4/BC5
   for single/dual channels, as engines do) with Compressonator at its highest-quality setting.
4. Quality: decode both to full-resolution float images; compute ꟻLIP and PSNR per channel group
   (albedo, normal, roughness/metal/AO). Normals also get mean angular error.
5. Memory: GPU-resident bytes as reported by the SDK for NTC; computed BCn sizes incl. mip chains.
6. Frame time: renderer sample in BCn-transcoded mode vs Inference on Sample; fixed camera path;
   30 s per run, 10 s warmup discarded, 5 runs per mode, alternating order (A B A B …),
   start each run at ≤ 55 °C. GPU time from the sample's timestamp queries; PresentMon as a cross-check.
7. Statistics: report median and IQR of per-frame GPU time; added cost = difference of medians, with a
   bootstrap 95% interval.

## 5. Configuration

Recorded per run by `mirage.bench.record`: commit, Python, OS, GPU name, driver. Also record: SDK commit,
graphics API (DX12 or Vulkan), Agility SDK / Vulkan SDK version, resolution, vsync **off**, frame cap **off**.

## 6. Baseline

BC7 via Compressonator (highest quality), sampled with hardware BCn decode — what shipping games use.
Second baseline: NTC Inference on Load (same disk savings, zero runtime cost, no VRAM saving).

## 7. Proposed improvement

None yet. This experiment establishes whether the existing technique pays off on this hardware class
before MIRAGE invests in anything built on top of it.

## 8. Correctness and quality

ꟻLIP (primary), PSNR, normal angular error. Visual side-by-side crops for the three worst materials.

## 9. Raw results

`results/EXP-001-*.json` (not yet produced).

## 10. Energy and memory

Memory: measured as above. **Energy: not measurable** — NVML power is not supported on this GPU
(see survey §0). Not reported.

## 11. Limitations and confounders

- The SDK sample is NVIDIA's implementation; a game engine's integration may cost more or less.
- Boost clock varies with temperature; record SM clock and temperature per run and start runs cool.
- Preview Agility SDK / driver features may change between versions.
- BC7 encoder setting choice moves the baseline; we use the highest-quality setting and say so.
- ꟻLIP on non-colour channels (normals, roughness) is an imperfect proxy for shaded appearance.
- One GPU, one driver: no generalisation to other cards.

## 12. Conclusion

Pending. Decision rule fixed now:
- H1 and H2 hold → continue: measure a VRAM-constrained scene end to end (does NTC avoid spilling past 8 GB?).
- H1 holds, H2 fails → revise: test Inference on Feedback; otherwise report "VRAM saving not affordable on 4060".
- H1 fails → abandon the NTC line for MIRAGE.

## Protocol clarifications (fixed 2026-12-04, before any NTC data existed)

Recorded after reading the SDK (commit `8311b54`, v0.10.1 BETA) and before any NTC compression was run,
so none of them was chosen with knowledge of NTC results.

1. **Baseline layout.** Two BCn layouts are measured. H1 is judged against the **packed** one,
   the stronger (smaller) baseline:
   - *packed* (engine practice): albedo BC7 · normal XY BC5 (Z rebuilt) · AO/roughness/metalness packed
     in one BC7 · displacement BC4.
   - *sdk_manifest*: the per-texture formats in each material's `Manifest.json` (mostly one BC4 per
     scalar channel, normal as BC7 RGB). Reported for reference; it inflates NTC's apparent saving.
2. **Material quality score.** Per semantic channel (albedo, normal, AO, roughness, metalness,
   displacement): ꟻLIP (LDR) on the channel as an RGB image (scalars replicated to grey, normals as
   encoded RGB). Material score = unweighted mean over the material's channels. PSNR and mean normal
   angular error are secondary.
3. **Reference images** are the SDK's source JPEGs as decoded. They are already lossy; both codecs are
   scored against the same reference.
4. **Material set.** The three PBR materials (MetalPlates013, PavingStones070, Tiles135D; all CC0 from
   AmbientCG). *Deviation:* `HdrChapel` (single HDR image, CC0 Poly Haven) is not a PBR material and
   needs a BC6H + HDR-ꟻLIP pipeline; it is excluded from H1 and may be reported separately.
5. **Memory** = bytes including a full mip chain (BCn computed analytically; NTC as reported by the SDK).
6. **Graphics API: Vulkan (`--vk`).** The DX12 Cooperative Vector path needs preview driver 620.12 and
   Windows Developer Mode; Vulkan `VK_NV_cooperative_vector` needs driver ≥ 570 (installed: 610.88).
7. **NTC compression runs on the GPU via CUDA** (SDK README). Producing NTC files is therefore a Gate 1
   step, not CPU-side preparation.
8. BC encoding: Compressonator 4.6.0 CLI (MIT), `-EncodeWith CPU`, BC7 `-Quality 1.0`, CPU decode.
   sRGB flags are ignored: data are compared in stored space for both codecs.

## Prerequisites (need human approval to install)

Visual Studio 2022 C++ build tools, CMake, CUDA Toolkit (check the SDK README for whether compression
needs it), Vulkan SDK or a DX12 Agility SDK preview as the SDK requires, Compressonator CLI, PresentMon,
`flip-evaluator` (pip). All free.

## Safety plan

All GPU runs via `py -m mirage run EXP-001 -- <command>` (reduce 75 °C / abort 80 °C / telemetry-loss
abort / VRAM budget 85% / 120 s timeout / interactive approval). Never unattended.
