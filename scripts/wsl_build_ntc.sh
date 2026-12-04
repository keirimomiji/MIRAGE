#!/usr/bin/env bash
# Build ntc-cli inside WSL2 (CPU compile only; runs nothing on the GPU).
#   wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/MIRAGE/scripts/wsl_build_ntc.sh
set -euo pipefail
COMMIT=8311b54b4ae6ff54e488799f18ffd12b40e7742d   # same SDK commit as the Windows build (v0.10.1 BETA)
SRC=/opt/RTXNTC
CUDA=/opt/cuda-13.3.1
export PATH="$CUDA/bin:$PATH"   # the build looks up bin2c on PATH

if [ ! -d "$SRC/.git" ]; then
  # Large binary assets are skipped; inputs are read from the Windows checkout under /mnt/d.
  GIT_LFS_SKIP_SMUDGE=1 git clone -q https://github.com/NVIDIA-RTX/RTXNTC "$SRC"
fi
cd "$SRC"
git -c advice.detachedHead=false checkout -q "$COMMIT"
GIT_LFS_SKIP_SMUDGE=1 git submodule update -q --init --recursive --depth 1

# Upstream bug: LibNTC pins DXC v1.10.2605.24 but ShaderMake builds a Linux file name that release does
# not have (404). Fetch the real asset ourselves, checked against GitHub's SHA-256, and point the build at it.
DXC=/opt/dxc-1.10.2605.24
if [ ! -x "$DXC/bin/dxc" ]; then
  mkdir -p "$DXC"
  curl -fsSL -o /tmp/dxc.tar.gz https://github.com/microsoft/DirectXShaderCompiler/releases/download/v1.10.2605.24/linux_dxc_preview_2026_05_22.x86_64.tar.gz
  echo "6119f59c4f758973cadc170607ba83e657dd2c6fb7ca3dfb7362717a4ece8d9e  /tmp/dxc.tar.gz" | sha256sum -c --quiet
  tar -xzf /tmp/dxc.tar.gz -C "$DXC" && rm /tmp/dxc.tar.gz
fi

rm -rf build
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGLFW_BUILD_WAYLAND=OFF \
  -DSHADERMAKE_FIND_DXC=OFF -DSHADERMAKE_DXC_PATH="$DXC/bin/dxc" \
  -DCMAKE_CXX_FLAGS=-mf16c `# Donut's float.cpp uses F16C intrinsics without enabling them (MSVC does not need it)` \
  -DCUDAToolkit_ROOT="$CUDA" -DCMAKE_CUDA_COMPILER="$CUDA/bin/nvcc" > build-configure.log 2>&1 \
  || { tail -30 build-configure.log; exit 1; }
cmake --build build --target ntc-cli > build.log 2>&1 || { tail -30 build.log; exit 1; }
find "$SRC" -name ntc-cli -type f -perm -u+x | head -1
