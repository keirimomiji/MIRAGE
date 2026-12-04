# Phase 0 literature and technology survey

Date: 2026-12-04. Scope: the technologies named in the project brief plus the closest competitors.
Labels: **[measured]** = measured on the MIRAGE machine; **[published]** = claimed by the cited source
(not reproduced by us); **[estimate]** = our back-of-envelope number.

Sources marked *(secondary)* are press or blog coverage; treat their numbers as unverified until the
primary source is read.

## 0. The machine

| Item | Value | Label |
|---|---|---|
| dGPU | GeForce RTX 4060 (AD107, 24 SMs, 8 GB GDDR6 128-bit, ~272 GB/s, 24 MB L2, PCIe 4.0 **x8**) | spec |
| dGPU FP32 peak | ~15 TFLOPS | spec |
| iGPU | Intel UHD 770 (32 EUs), roughly 0.8 TFLOPS FP32 | [estimate] |
| Driver | 610.88 | [measured] |
| NVML power / energy counters | **Not Supported** (`nvmlDeviceGetPowerUsage`, `nvmlDeviceGetTotalEnergyConsumption`, `nvidia-smi power.draw*` = N/A) | [measured] |
| Thermal thresholds reported by NVML | slowdown 95 °C, shutdown 100 °C (MIRAGE uses 75/80 °C, far below) | [measured] |
| CUDA toolkit, CMake | not installed | [measured] |

The missing power counters are the single most important Phase 0 finding for MIRAGE Compute: **no
energy claim can be made on this machine without an external meter.** Forum reports describe the same
N/A on other RTX 4060s; no official NVIDIA explanation was found
([NVIDIA forum](https://forums.developer.nvidia.com/t/issue-reading-gpu-power-rtx-4060/381422.md),
[EndeavourOS forum](https://forum.endeavouros.com/t/issue-nvidia-rtx-4060-power-draw-metrics-show-as-n-a/67045)).

## 1. Neural texture compression (MIRAGE Graphics: memory)

**NVIDIA RTX Neural Texture Compression (NTC).** Based on Vaidyanathan et al., *Random-Access Neural
Compression of Material Textures*, SIGGRAPH 2023. SDK: [NVIDIA-RTX/RTXNTC](https://github.com/NVIDIA-RTX/RTXNTC).
Three modes matter:

- *Inference on Load*: decode NTC → BCn at load time. Saves disk/download size, **not VRAM**; no runtime cost.
- *Inference on Sample*: decode per texture sample in the shader. Saves VRAM; costs frame time.
- *Inference on Feedback*: sampler-feedback-driven middle ground.

Published numbers: up to ~96% VRAM reduction in NVIDIA's beta demo *(secondary,
[Tom's Hardware](https://www.tomshardware.com/pc-components/gpus/nvidias-new-tech-reduces-vram-usage-by-up-to-96-percent-in-beta-demo-rtx-neural-texture-compression-looks-impressive))*.
Third-party test: **laptop** RTX 4060, Inference on Sample at 1080p ≈ 0.70–0.85 ms/frame extra; RTX 5060
≈ 0.60–0.70 ms *(secondary, [Tom's Hardware benchmark](https://www.tomshardware.com/uk/pc-components/gpus/benchmarking-nvidias-rtx-neural-texture-compression-tech-that-can-reduce-vram-usage-by-over-80-percent),
[mezha.ua](https://mezha.ua/en/news/nvidia-neural-texture-compression-test-310274/amp/))*. An NVIDIA
developer is quoted saying on-sample is only viable on the fastest GPUs. The DX12 path used a preview
Agility SDK (Shader Model 6.9 cooperative vectors).

**AMD.** Fujieda & Harada, *Neural Texture Block Compression*, EGSR 2024 — network outputs BC blocks, so it
saves storage, not runtime VRAM beyond BCn
([Tom's Hardware](https://www.tomshardware.com/pc-components/gpus/amd-to-present-neural-texture-block-compression-in-london-rivals-nvidias-texture-compression-research)).
MiniDXNN (GPUOpen) adds DX12 neural texture compression samples
([GameDev.net](https://gamedev.net/news/5084/)). PEPS positional-encoding work at I3D 2026
*(secondary, [Wccftech](https://wccftech.com/amd-peps-research-pushes-neural-texture-compression-cutting-model-parameters-by-25-percent-at-comparable-quality/amp/))*.

**Classical baselines.** BC7 (and BC1/BC4/BC5 for specific channels) via mature encoders: AMD
Compressonator (MIT), bc7enc_rdo / bc7e.ispc ([repo](https://github.com/richgel999/bc7enc_rdo_devel/);
licence to verify), NVIDIA Texture Tools. No recent independent head-to-head of encoder quality was found;
the bc7enc_rdo author warns that PSNR alone misranks RDO encoders. Quality metric of choice:
ꟻLIP (Andersson et al., HPG 2020; BSD-3) plus PSNR, per channel.

**Gap for MIRAGE.** Independent, quality-matched measurements of NTC on *desktop 8 GB* cards are thin
(only laptop 4060 data, secondhand). This is a **measurement gap, not an invention gap**.

## 2. Temporal reuse and upscaling (Graphics: performance)

DLSS (Super Resolution, Ray Reconstruction, Frame Generation), AMD FSR (now including the ML-based
"Redstone" set, MIT-licensed SDK — [GPUOpen](https://gpuopen.com/learn/amd-fsr-redstone-developers-neural-rendering/)),
Intel XeSS, and engine TAA/TSR are mature, vendor-trained and integrated into engines. A small team without
training data at scale will not beat them. Frame generation does not raise native performance and adds
latency. **Gap: none realistic for MIRAGE.** At most, measurement studies.

## 3. Heterogeneous iGPU + dGPU (Graphics: heterogeneous processing)

DX12 explicit multi-adapter has existed since 2015; Microsoft's UE4 demo offloaded post-processing to an
Intel iGPU ([DirectX blog](https://devblogs.microsoft.com/directx/directx-12-multiadapter-lighting-up-dormant-silicon-and-making-it-work-for-you/)).
It is essentially unused in shipping games because it costs significant engine effort and the GPUs are
very unequal. Here the iGPU has roughly 5% of the dGPU's FP32 throughput **[estimate]**, and cross-adapter
copies go through system memory over a PCIe 4.0 x8 link. The theoretical ceiling is a few percent, before
copy and synchronisation costs. The one established, useful iGPU role is media encode/decode (Quick Sync),
which apps like OBS already support. **Recommendation: deprioritise.**

## 4. Compute kernels (MIRAGE Compute)

- **cuBLAS / cuBLASLt** and **CUTLASS 4.x** (CuTe DSL in Python; [changelog](https://docs.nvidia.com/cutlass/4.8.1/CHANGELOG.html)): the reference
  for GEMM. Beating them on standard shapes on Ada is not a realistic goal.
- **FlashAttention**: FA2 supports Ada (RTX 40); FA3 targets Hopper; FA4 (CuTe DSL) targets Blackwell
  ([arXiv 2603.05451](https://arxiv.org/abs/2603.05451v1)). PyTorch SDPA already dispatches FA2-class kernels
  on this GPU. **Gap on a 4060: none for standard attention.**
- **Triton**: practical for custom fused kernels; its autotuner is a free baseline for tuning studies.

## 5. Automated kernel discovery

- **AlphaEvolve** (DeepMind, May 2025, [blog](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)):
  [published] 23% faster Gemini matmul kernel (≈1% training time), up to 32.5% on a FlashAttention kernel
  at XLA IR level. No independent reproduction found. Not released; **OpenEvolve** is an open re-implementation.
- **AutoKernel** (RightNow AI, [arXiv 2603.21331](https://arxiv.org/abs/2603.21331)): LLM keep/revert loop over
  one kernel file, fixed harness checks correctness and speed, ~90 s per iteration, Triton and CUDA C++,
  model-level profiling with Amdahl-weighted effort. [published] up to 5.29× over PyTorch eager on RMSNorm (H100).
  Note: "vs eager" is a weak baseline; torch.compile is the fair one.
- Crowded field: KernelBench (Stanford, 2025), Astra ([arXiv 2509.07506](https://arxiv.org/abs/2509.07506)),
  Kernel Forge, EGG, KernelArc (all 2025–26).
- Known failure mode: LLM-generated kernels "winning" by exploiting the evaluation harness (reported for
  Sakana AI's CUDA Engineer in 2025; also flagged by KernelBench authors).

**Conflict with MIRAGE rules.** These systems execute many unreviewed, machine-generated kernels per hour.
MIRAGE forbids executing unreviewed AI-generated GPU kernels. Human review per candidate removes the
method's throughput. **Not feasible under current rules; novelty would be low anyway.**

## 6. Autotuning and energy

**Kernel Tuner** (van Werkhoven, FGCS 2019; Netherlands eScience Center, Apache-2.0). Energy work:
Schoonhoven et al., *Going green*, 2022 ([arXiv 2211.07260](https://arxiv.org/pdf/2211.07260)) —
[published] on A100 GEMM, −27.5% speed bought +50.9% energy efficiency, mainly via **clock-frequency tuning**,
measured with NVML or the external PowerSensor2.

On this machine both levers are unavailable: **clock changes are forbidden by the safety rules** and
**NVML power is not supported**. Kernel Tuner's ordinary parameter tuning (block sizes, tiling) remains
usable but is well-trodden.

## 7. AMD GPUOpen as a source of open baselines

GPUOpen publishes MIT-licensed, mostly vendor-neutral components: FSR SDK (formerly FidelityFX SDK),
Compressonator, Brixelizer, profiling tools ([gpuopen.com](https://gpuopen.com)). Most run on NVIDIA
hardware, which makes them useful open baselines and reference implementations.

## 8. Licences to verify before any redistribution

| Component | Licence (as understood; verify) |
|---|---|
| RTXNTC SDK | NVIDIA RTX SDKs LICENSE (read 2026-12-04): use and modify samples; redistribution only as object code inside an app with material additional functionality; developer tools internal use only. **Do not vendor** |
| CUDA Toolkit components | NVIDIA CUDA EULA; installed locally, not redistributed |
| DLSS SDK | NVIDIA proprietary |
| FSR / FidelityFX SDK | MIT |
| Compressonator 4.6.0 | MIT (verified in the release's `license/license.txt`) |
| Sample materials (AmbientCG, Poly Haven) | CC0 |
| ꟻLIP | BSD-3-Clause |
| PresentMon | MIT |
| Kernel Tuner | Apache-2.0 |
| CUTLASS | BSD-3-Clause |
| bc7enc_rdo | verify |

## 9. Sitting between the render pipeline and the driver (owner request, 2026-12-04)

| Mechanism | What it gives | Supported? | Anti-cheat risk | MIRAGE use |
|---|---|---|---|---|
| **ETW tracing** (PresentMon, `Microsoft-Windows-DxgKrnl`/DXGI providers) | Per-app present/frame times, latency, GPU busy — observed, not intercepted | Yes (documented OS facility; used by PresentMon, FrameView, CapFrameX) | None known: nothing touches the game | **Use first** for per-game stats. Needs admin or membership in *Performance Log Users* |
| **Windows GPU performance counters** | Per-process 3D-engine load, dedicated VRAM | Yes | None | In use by `mirage monitor` |
| **Vulkan layers** (explicit, opt-in via loader) | Full interception of Vulkan calls between app and driver | Yes (Khronos loader spec) | Explicit layers only load when requested; implicit layers can be flagged by anti-cheat | Research apps only (e.g. NTC renderer), never forced into games |
| D3D11/12 proxy DLLs (ReShade-style `dxgi.dll` in the game folder) | Interception of D3D calls | Not supported by Microsoft for third parties | Real: modifies the game folder; bans reported in protected games | **Excluded** for protected games by MIRAGE rules; controlled research apps only, if ever |
| DLL injection / detours, kernel drivers | Anything | No | High | **Excluded** (CONTRIBUTING.md) |

A hook by itself saves nothing; it only provides the place where a technique could run. Any technique
placed there must first pass an EXP-style measurement against the best existing tool.

## 10. Summary of gaps

| Area | Realistic gap for MIRAGE | Kind |
|---|---|---|
| Neural texture compression on 8 GB cards | Independent, quality-matched desktop measurements | Measurement |
| Upscaling / temporal reuse | None | — |
| iGPU + dGPU | Tiny ceiling | — |
| GEMM / attention kernels | None on standard shapes | — |
| LLM kernel search | Blocked by safety rules; crowded | — |
| Energy per workload | Blocked until an external meter exists | Instrumentation |
