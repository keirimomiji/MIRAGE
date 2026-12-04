# Toolchain (installed 2026-12-04, Gate 0)

Everything lives on **D:** at the owner's request, except the Windows SDK, which Visual Studio always
installs to `C:\Program Files (x86)\Windows Kits` (1.7 GB measured). Nothing is vendored into git.

| Tool | Version | Location | Source / integrity |
|---|---|---|---|
| Visual Studio 2022 Build Tools (MSVC, CMake, Ninja) | 17.14.37906.3 | `D:\Tools\VS2022BuildTools` (shared: `D:\Tools\VSShared`) | winget `Microsoft.VisualStudio.2022.BuildTools`, `--nocache` |
| Windows SDK | 10.0.26100.0 | `C:\Program Files (x86)\Windows Kits\10` | via VS installer |
| CUDA Toolkit (subset: nvcc, libnvvm, cudart, crt, cccl) | 13.3.1 (nvcc 13.3.73) | `D:\Tools\CUDA\13.3.1` | NVIDIA redist zips, SHA-256 checked against `redistrib_13.3.1.json` |
| Compressonator CLI | 4.6.0 | `D:\Tools\Compressonator\compressonatorcli-4.6.0-win64` | GitHub release, SHA-256 `6fb42c9b…43d5` |
| PresentMon (console) | 2.6.0 | `D:\Tools\PresentMon` | GitHub release, SHA-256 `b2a706bc…f1af` |
| Python venv | 3.14.6 | `D:\MIRAGE\.venv` | numpy, pillow, flip-evaluator 1.7 (built from sdist: no cp314 wheel) |
| RTXNTC SDK | v0.10.1 BETA, commit `8311b54` | `D:\MIRAGE\external\RTXNTC` (git-ignored) | GitHub, recursive submodules |

The SDK build also downloads DXC and Slang shader compilers from GitHub (ShaderMake), into its build folder.

## WSL2 (for running NTC tools; Smart App Control blocks them on Windows, F-004)

| Tool | Version | Location |
|---|---|---|
| WSL | 3.0.5 (kernel 6.18.58) | Windows component (`C:\Program Files\WSL`, 1.1 GB, cannot be moved) |
| Ubuntu | 24.04.5 LTS | `D:\WSL\Ubuntu-24.04\ext4.vhdx` |
| Build tools, X11 headers, CUDA 13.3.1 subset | Ubuntu packages; CUDA in `/opt/cuda-13.3.1` (SHA-256 checked) | inside the VHDX |
| RTXNTC `ntc-cli` | commit `8311b54`, `/opt/RTXNTC` | inside the VHDX |

```powershell
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/MIRAGE/scripts/wsl_setup.sh
wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/MIRAGE/scripts/wsl_build_ntc.sh
```

The GPU is reached through the Windows driver (`/usr/lib/wsl/lib/libcuda.so`); no Linux driver is installed.

## Build the NTC SDK

```bat
call D:\Tools\VS2022BuildTools\VC\Auxiliary\Build\vcvars64.bat
set PATH=D:\Tools\VS2022BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;D:\Tools\VS2022BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;D:\Tools\CUDA\13.3.1\bin;%PATH%
cd /d D:\MIRAGE\external\RTXNTC
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCUDAToolkit_ROOT=D:\Tools\CUDA\13.3.1 -DCMAKE_CUDA_COMPILER=D:\Tools\CUDA\13.3.1\bin\nvcc.exe
cmake --build build
```

Pip and build temp files: set `TEMP`/`TMP` to `D:\Tools\tmp` and use `pip --no-cache-dir` to keep C: clean.
