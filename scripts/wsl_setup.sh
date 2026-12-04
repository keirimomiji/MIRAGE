#!/usr/bin/env bash
# Build environment for the NTC SDK inside WSL2 Ubuntu 24.04 (run as root). CPU-side setup only:
# installs compilers and a CUDA 13.3.1 subset; runs nothing on the GPU.
#   wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/MIRAGE/scripts/wsl_setup.sh
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q build-essential cmake ninja-build git git-lfs curl python3 jq \
  libx11-dev libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev

# CUDA: same five components as on Windows, from NVIDIA's redist index, SHA-256 checked.
CUDA=/opt/cuda-13.3.1
BASE=https://developer.download.nvidia.com/compute/cuda/redist/
if [ ! -x "$CUDA/bin/nvcc" ]; then
  manifest=$(curl -fsSL "${BASE}redistrib_13.3.1.json")
  tmp=$(mktemp -d)
  mkdir -p "$CUDA"
  for c in cuda_nvcc libnvvm cuda_cudart cuda_crt cccl; do
    path=$(jq -r ".${c}[\"linux-x86_64\"].relative_path" <<<"$manifest")
    sum=$(jq -r ".${c}[\"linux-x86_64\"].sha256" <<<"$manifest")
    curl -fsSL -o "$tmp/c.tar.xz" "$BASE$path"
    echo "$sum  $tmp/c.tar.xz" | sha256sum -c --quiet
    tar -xJf "$tmp/c.tar.xz" -C "$CUDA" --strip-components=1
    echo "$c ok"
  done
  rm -rf "$tmp"
fi
[ -e "$CUDA/lib64" ] || ln -s lib "$CUDA/lib64"   # redist zips use lib/, nvcc expects lib64/
"$CUDA/bin/nvcc" --version | tail -1
