"""CPU-only checks of the EXP-001 baseline helpers (needs numpy + pillow)."""
import importlib.util
import unittest
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location(
    "bc_baseline", Path(__file__).resolve().parents[1] / "experiments" / "exp001" / "bc_baseline.py")
bc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bc)


h1_spec = importlib.util.spec_from_file_location(
    "ntc_h1", Path(__file__).resolve().parents[1] / "experiments" / "exp001" / "ntc_h1.py")
h1 = importlib.util.module_from_spec(h1_spec)
h1_spec.loader.exec_module(h1)


class H1Rule(unittest.TestCase):
    def test_smallest_bitrate_reaching_quality(self):
        layout = {"material_flip_mean": 0.02, "total_bytes_with_mips": 1000}
        pts = [{"bpp": 2, "bytes": 100, "material_flip_mean": 0.05},
               {"bpp": 4, "bytes": 200, "material_flip_mean": 0.02},   # first to reach it
               {"bpp": 8, "bytes": 400, "material_flip_mean": 0.01}]
        self.assertEqual(h1.h1_for(pts, layout), {"reached": True, "bpp": 4, "ratio": 0.2})
        self.assertFalse(h1.h1_for(pts[:1], layout)["reached"])


class Helpers(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(bc.bytes_base("BC7", 2048, 2048), 2048 * 2048)          # 8 bpp
        self.assertEqual(bc.bytes_base("BC4", 2048, 2048), 2048 * 2048 // 2)     # 4 bpp
        self.assertEqual(bc.bytes_with_mips("BC7", 4, 4), 16 * 3)               # 4x4, 2x2, 1x1 -> 1 block each
        self.assertAlmostEqual(bc.bytes_with_mips("BC7", 2048, 2048) / (2048 * 2048), 4 / 3, places=3)

    def test_normal_z_rebuild(self):
        up = np.array([[[128, 128, 0]]], np.uint8)          # x=y≈0 -> z≈1
        self.assertGreaterEqual(bc.unpack_normal_xy(up[..., :2])[0, 0, 2], 254)

    def test_normal_length_ignored(self):
        short = np.array([[[128, 128, 230]]], np.uint8)     # points +Z, length ~0.8
        unit = np.array([[[128, 128, 255]]], np.uint8)      # same direction, unit length
        self.assertEqual(bc.channel_metrics("Normal", short, unit)["psnr_db"], float("inf"))

    def test_metrics(self):
        a = np.full((4, 4, 3), 100, np.uint8)
        self.assertEqual(bc.psnr(a, a), float("inf"))
        self.assertAlmostEqual(bc.normal_angle_deg(a, a), 0, places=3)


if __name__ == "__main__":
    unittest.main()
