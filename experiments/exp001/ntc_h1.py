"""EXP-001 H1 scoring (CPU only): NTC-decoded images vs sources, with the BCn baseline's own metric code.

Reads work/exp001/ntc/<material>/bpp<B>/ (from scripts/exp001_ntc_h1.sh) and the official BCn result,
applies the pre-registered H1 rule and records everything in results/.
Run with the project venv:  .venv\\Scripts\\python.exe experiments\\exp001\\ntc_h1.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import bc_baseline as bc  # noqa: E402  same load/metric code as the baseline
from mirage import bench  # noqa: E402

NTC = bc.ROOT / "work" / "exp001" / "ntc"
BASELINE = bc.ROOT / "results" / "EXP-001-bc-baseline-20261204T175326Z.json"  # official run (EXP-001 §9)
LAYOUTS = ("sdk_manifest", "packed")


def score_point(mdir, src, outdir):
    """Material ꟻLIP and per-channel metrics for one NTC bitrate."""
    names = {next(iter(t["semantics"])): t["name"] for t in json.loads((mdir / "Manifest.json").read_text())["textures"]}
    channels = {ch: bc.channel_metrics(ch, bc.as_rgb(src[ch]), bc.as_rgb(bc.load(outdir / f"{names[ch]}.png")))
                for ch in bc.SOURCE_FILES if ch in src}
    return {"bytes": (outdir / f"{mdir.name}.ntc").stat().st_size,
            "material_flip_mean": sum(c["flip_mean"] for c in channels.values()) / len(channels),
            "channels": channels}


def h1_for(points, layout):
    """Smallest bitrate reaching the layout's quality, and its byte ratio (None if none reached it)."""
    ok = [p for p in points if p["material_flip_mean"] <= layout["material_flip_mean"]]
    if not ok:
        return {"reached": False, "ratio": None, "bpp": None}
    best = min(ok, key=lambda p: p["bpp"])
    return {"reached": True, "bpp": best["bpp"], "ratio": best["bytes"] / layout["total_bytes_with_mips"]}


def main():
    baseline = json.loads(BASELINE.read_text())["raw"]["materials"]
    raw = {"baseline_file": BASELINE.name, "materials": {}}
    for mname, base in baseline.items():
        mdir = bc.MATERIALS / mname
        src = {ch: bc.load(mdir / f) for ch, f in bc.SOURCE_FILES.items() if (mdir / f).exists()}
        points = []
        for d in sorted((NTC / mname).glob("bpp*"), key=lambda p: int(p.name[3:])):
            if (d / "done").exists():
                points.append({"bpp": int(d.name[3:]), **score_point(mdir, src, d)})
                p = points[-1]
                print(f"{mname:16} {p['bpp']:2} bpp  {p['bytes'] / 2**20:5.2f} MiB  flip={p['material_flip_mean']:.4f}")
        raw["materials"][mname] = {"points": points,
                                   "h1": {lay: h1_for(points, base["layouts"][lay]) for lay in LAYOUTS}}

    # Pre-registered rule: on the median material, against both layouts, bytes ratio <= 0.5.
    verdict = {}
    for lay in LAYOUTS:
        ratios = sorted((m["h1"][lay]["ratio"] if m["h1"][lay]["reached"] else float("inf"))
                        for m in raw["materials"].values())
        median = ratios[len(ratios) // 2]
        verdict[lay] = {"median_ratio": median, "holds": median <= 0.5}
        print(f"H1 vs {lay:13} median byte ratio at matched quality: {median:.3f} -> "
              f"{'HOLDS' if median <= 0.5 else 'FAILS'}")
    complete = all(len(m["points"]) == 9 for m in raw["materials"].values())
    raw["verdict"] = {"per_layout": verdict, "complete": complete,
                      "h1_holds": complete and all(v["holds"] for v in verdict.values())}
    print("H1:", "HOLDS" if raw["verdict"]["h1_holds"] else ("FAILS" if complete else "incomplete data"))
    print("wrote", bench.record("EXP-001-ntc-h1", raw))


if __name__ == "__main__":
    main()
