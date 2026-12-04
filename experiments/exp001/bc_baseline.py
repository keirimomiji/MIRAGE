"""EXP-001 CPU side: BCn baseline memory and quality for the RTXNTC sample PBR materials.

CPU only: Compressonator is forced to `-EncodeWith CPU` and decodes on the CPU (its default).
Run with the project venv:  .venv\\Scripts\\python.exe experiments\\exp001\\bc_baseline.py
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mirage import bench  # noqa: E402

CLI = Path(r"D:\Tools\Compressonator\compressonatorcli-4.6.0-win64\compressonatorcli.exe")
MATERIALS = ROOT / "external" / "RTXNTC" / "assets" / "materials"
WORK = ROOT / "work" / "exp001"
BLOCK_BYTES = {"BC1": 8, "BC4": 8, "BC5": 16, "BC7": 16}
SOURCE_FILES = {"Albedo": "Color.jpg", "Normal": "NormalDX.jpg", "Occlusion": "AmbientOcclusion.jpg",
                "Roughness": "Roughness.jpg", "Metalness": "Metalness.jpg", "Displacement": "Displacement.jpg"}

try:
    import flip_evaluator
except ImportError:  # wheel unavailable for this Python; results then carry flip = None
    flip_evaluator = None


def load(path):
    """uint8 HxWx3 for colour/normal sources, HxW for single-channel ones."""
    img = Image.open(path)
    return np.asarray(img.convert("L" if img.mode in ("L", "I;16", "I") else "RGB"))


def bytes_base(fmt, w, h):
    return math.ceil(w / 4) * math.ceil(h / 4) * BLOCK_BYTES[fmt]


def bytes_with_mips(fmt, w, h):
    total = 0
    while True:
        total += bytes_base(fmt, w, h)
        if w == 1 and h == 1:
            return total
        w, h = max(1, w // 2), max(1, h // 2)


def encode_decode(rgb, fmt, name):
    """Encode an HxWx3 uint8 image to `fmt` on the CPU and decode it back. Returns HxWx3 uint8."""
    src, dds, out = WORK / f"{name}.png", WORK / f"{name}.{fmt}.dds", WORK / f"{name}.{fmt}.decoded.png"
    # shortcut: cache keyed on file name only; delete work/exp001 if sources, tool or settings change.
    if not out.exists():
        Image.fromarray(rgb).save(src)
        args = [str(CLI), "-noprogress", "-EncodeWith", "CPU", "-fd", fmt]
        if fmt == "BC7":
            args += ["-Quality", "1.0"]  # highest quality: the strongest baseline
        low = {"creationflags": getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)}  # keep the PC responsive
        subprocess.run(args + [str(src), str(dds)], check=True, capture_output=True, **low)
        subprocess.run([str(CLI), "-noprogress", str(dds), str(out)], check=True, capture_output=True, **low)
    dec = np.asarray(Image.open(out).convert("RGB"))
    assert dec.shape == rgb.shape, (dec.shape, rgb.shape)
    return dec


def unpack_normal_xy(xy):
    """BC5 stores X,Y; rebuild Z so the result is comparable with an RGB normal map."""
    v = xy.astype(np.float64) / 255 * 2 - 1
    z = np.sqrt(np.clip(1 - v[..., 0] ** 2 - v[..., 1] ** 2, 0, 1))
    return np.dstack([xy, np.round((z + 1) / 2 * 255)]).astype(np.uint8)


def psnr(ref, test):
    mse = np.mean((ref.astype(np.float64) - test.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * math.log10(255 ** 2 / mse)


def normal_angle_deg(ref, test):
    def unit(n):
        v = n.astype(np.float64) / 255 * 2 - 1
        return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)
    cos = np.clip(np.sum(unit(ref) * unit(test), axis=-1), -1, 1)
    return float(np.degrees(np.arccos(cos)).mean())


def flip_mean(ref, test):
    if flip_evaluator is None:
        return None
    to_f = lambda a: np.ascontiguousarray(a.astype(np.float32) / 255)
    _, mean, _ = flip_evaluator.evaluate(to_f(ref), to_f(test), "LDR")
    return float(mean)


def as_rgb(a):
    return a if a.ndim == 3 else np.dstack([a, a, a])


def unit_normal_rgb(n):
    """Re-encode a normal map as unit vectors. Source maps are not unit length (mean ~0.91), so
    without this a codec that rebuilds Z (BC5) is penalised for length, not direction."""
    v = n.astype(np.float64) / 255 * 2 - 1
    v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)
    return np.round((v + 1) / 2 * 255).astype(np.uint8)


def channel_metrics(name, ref, test):
    """ref/test as HxWx3 uint8 in the channel's natural encoding."""
    if name == "Normal":
        ref, test = unit_normal_rgb(ref), unit_normal_rgb(test)
    m = {"psnr_db": psnr(ref, test), "flip_mean": flip_mean(ref, test)}
    if name == "Normal":
        m["normal_angle_deg"] = normal_angle_deg(ref, test)
    return m


def layouts(src):
    """Yield (layout, list of (texture name, format, HxWx3 input, {channel: extractor(decoded)}))."""
    zeros = np.zeros(src["Albedo"].shape[:2], np.uint8)
    # SDK manifest layout: one BC texture per source texture, formats from Manifest.json.
    manifest = json.loads((src["_dir"] / "Manifest.json").read_text())
    per_tex = []
    for t in manifest["textures"]:
        ch = next(iter(t["semantics"]))
        img = as_rgb(src[ch])
        extract = (lambda d: d) if ch in ("Albedo", "Normal") else (lambda d: d[..., 0])
        per_tex.append((ch, t["bcFormat"], img, {ch: extract}))
    yield "sdk_manifest", per_tex
    # Packed engine layout (stronger baseline): albedo BC7, normal XY BC5, AO/rough/metal BC7, height BC4.
    orm = np.dstack([src["Occlusion"], src["Roughness"], src.get("Metalness", zeros)])
    packed = [
        ("Albedo", "BC7", src["Albedo"], {"Albedo": lambda d: d}),
        ("NormalXY", "BC5", np.dstack([src["Normal"][..., :2], zeros]),
         {"Normal": lambda d: unpack_normal_xy(d[..., :2])}),
        ("ORM", "BC7", orm, {"Occlusion": lambda d: d[..., 0], "Roughness": lambda d: d[..., 1],
                              **({"Metalness": lambda d: d[..., 2]} if "Metalness" in src else {})}),
        ("Displacement", "BC4", as_rgb(src["Displacement"]), {"Displacement": lambda d: d[..., 0]}),
    ]
    yield "packed", packed


def run_material(mdir):
    src = {"_dir": mdir}
    for ch, f in SOURCE_FILES.items():
        if (mdir / f).exists():
            src[ch] = load(mdir / f)
    h, w = src["Albedo"].shape[:2]
    out = {"width": w, "height": h, "channels": [c for c in SOURCE_FILES if c in src], "layouts": {}}
    for layout, textures in layouts(src):
        res = {"textures": [], "channels": {}}
        for tex, fmt, img, extractors in textures:
            dec = encode_decode(img, fmt, f"{mdir.name}.{layout}.{tex}")
            res["textures"].append({"name": tex, "format": fmt, "bytes_with_mips": bytes_with_mips(fmt, w, h),
                                    "bytes_base": bytes_base(fmt, w, h)})
            for ch, ext in extractors.items():
                res["channels"][ch] = channel_metrics(ch, as_rgb(src[ch]), as_rgb(ext(dec)))
        res["total_bytes_with_mips"] = sum(t["bytes_with_mips"] for t in res["textures"])
        res["bits_per_texel_base"] = 8 * sum(t["bytes_base"] for t in res["textures"]) / (w * h)
        flips = [c["flip_mean"] for c in res["channels"].values()]
        res["material_flip_mean"] = None if None in flips else sum(flips) / len(flips)
        out["layouts"][layout] = res
        print(f"{mdir.name:16} {layout:13} {res['bits_per_texel_base']:5.1f} bpp  "
              f"{res['total_bytes_with_mips'] / 2**20:6.2f} MiB  flip={res['material_flip_mean']}")
    return out


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    mats = sorted(d for d in MATERIALS.iterdir() if (d / "Manifest.json").exists())
    raw = {"tool": str(CLI), "flip_evaluator": getattr(flip_evaluator, "__version__", None),
           "materials": {m.name: run_material(m) for m in mats}}
    print("wrote", bench.record("EXP-001-bc-baseline", raw))


if __name__ == "__main__":
    main()
