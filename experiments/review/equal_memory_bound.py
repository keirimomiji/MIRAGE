"""Independent review check R-01 (CPU only): is NTC better than *lower-resolution* textures at equal memory?

Downsamples each source map (box filter, like mip generation) and upsamples it back with bilinear filtering,
then scores it with EXP-001's own metric code. No BC compression is applied, so this is an optimistic
bound for "BCn at reduced resolution": real BCn at that size can only score worse. If NTC beats the bound
at no more memory, it beats reduced-resolution BCn too.
Run: .venv\\Scripts\\python.exe experiments\\review\\equal_memory_bound.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "exp001"))
import bc_baseline as bc  # noqa: E402

PACKED_MIB_2048 = 18.67  # packed BCn layout incl. mips at 2048^2 (EXP-001 §9)


def resample(a, size):
    im = Image.fromarray(a)
    return np.asarray(im.resize((size, size), Image.BOX).resize(im.size, Image.BILINEAR))


def main():
    h1 = json.loads(sorted((ROOT / "results").glob("EXP-001-ntc-h1-*.json"))[-1].read_text())["raw"]["materials"]
    for mname, m in h1.items():
        mdir = bc.MATERIALS / mname
        src = {ch: bc.load(mdir / f) for ch, f in bc.SOURCE_FILES.items() if (mdir / f).exists()}
        for size in (1024, 512):
            flips = [bc.channel_metrics(ch, bc.as_rgb(a), bc.as_rgb(resample(a, size)))["flip_mean"]
                     for ch, a in src.items()]
            print(f"{mname:16} unc. {size}^2 upsampled  flip={sum(flips) / len(flips):.4f}  "
                  f"(BCn at this size: {PACKED_MIB_2048 / (2048 // size) ** 2:.2f} MiB)")
        for p in m["points"]:
            print(f"{mname:16} NTC {p['bpp']:2} bpp  {p['bytes'] / 2**20:5.2f} MiB  flip={p['material_flip_mean']:.4f}")


if __name__ == "__main__":
    main()
