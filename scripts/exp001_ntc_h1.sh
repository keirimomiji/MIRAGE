#!/usr/bin/env bash
# EXP-001 H1: NTC-compress each sample material at fixed bitrates (with full mip chains) and save the
# decoded images for CPU-side scoring. THIS IS A GPU WORKLOAD (CUDA). Run it only through the guard,
# approved by the owner at a terminal:
#   py -m mirage run EXP-001 --timeout 1800 -- wsl -d Ubuntu-24.04 -u root -- bash /mnt/d/MIRAGE/scripts/exp001_ntc_h1.sh
# Resumable: finished (material, bitrate) pairs are skipped.
set -euo pipefail
CLI=$(find /opt/RTXNTC -name ntc-cli -type f -perm -u+x | head -1)
SRC=/mnt/d/MIRAGE/external/RTXNTC/assets/materials
OUT=/mnt/d/MIRAGE/work/exp001/ntc
BPPS="2 3 4 5 6 8 10 12 14"   # pre-registered in EXP-001; 14 bpp is ~50% of the 28 bpp BCn layouts

for m in MetalPlates013 PavingStones070 Tiles135D; do
  for bpp in $BPPS; do
    d="$OUT/$m/bpp$bpp"
    [ -f "$d/done" ] && continue
    mkdir -p "$d"
    echo "$(date +%T) $m ${bpp} bpp"
    "$CLI" --loadManifest "$SRC/$m/Manifest.json" --generateMips --compress --bitsPerPixel "$bpp" \
           --decompress --saveCompressed "$d/$m.ntc" --saveImages "$d" --imageFormat PNG --bcFormat none > "$d/log.txt" 2>&1 \
      || { echo "ntc-cli failed, see $d/log.txt"; tail -3 "$d/log.txt"; exit 1; }
    touch "$d/done"
  done
done
echo "all done"
