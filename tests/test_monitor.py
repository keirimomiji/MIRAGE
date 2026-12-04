"""CPU-only tests for the monitor's parsing and aggregation (no counters, no GPU)."""
import unittest

from mirage import monitor
from mirage.telemetry import Sample

LUID_N, LUID_I = "0x00000000_0x0000e08c", "0x00000000_0x0000f111"
LINES = [
    rf"\\pc\gpu engine(pid_100_luid_{LUID_N}_phys_0_eng_0_engtype_3d)\utilization percentage" + "\t40",
    rf"\\pc\gpu engine(pid_100_luid_{LUID_N}_phys_0_eng_1_engtype_3d)\utilization percentage" + "\t70",
    rf"\\pc\gpu process memory(pid_100_luid_{LUID_N}_phys_0)\dedicated usage" + f"\t{512 * 2**20}",
    rf"\\pc\gpu process memory(pid_200_luid_{LUID_I}_phys_0)\dedicated usage" + f"\t{64 * 2**20}",
    rf"\\pc\gpu adapter memory(luid_{LUID_N}_phys_0)\dedicated usage" + f"\t{2000 * 2**20}",
    rf"\\pc\gpu adapter memory(luid_{LUID_I}_phys_0)\dedicated usage" + f"\t{100 * 2**20}",
]


class Monitor(unittest.TestCase):
    def test_parse_and_pick_nvidia(self):
        adapters, apps = monitor.parse_counters(LINES, {"100": "game", "200": "browser"})
        self.assertEqual(apps[(100, LUID_N)]["util"], 100.0)  # 40 + 70 clamped
        self.assertEqual(apps[(100, LUID_N)]["vram"], 512 * 2**20)
        self.assertEqual(monitor.nvidia_luid(adapters, 1990), LUID_N)

    def test_store_and_summary(self):
        db = monitor.connect(":memory:")
        adapters, apps = monitor.parse_counters(LINES, {"100": "game", "200": "browser"})
        for i in range(3):
            monitor.store(db, 1000 + 5 * i, Sample(60, 1990, 8188, 90, 2500, None), adapters, apps)
        s = monitor.summary(db, 3600, now=1100)
        self.assertEqual([a["name"] for a in s["apps"]], ["game"])  # iGPU app excluded
        self.assertAlmostEqual(s["apps"][0]["vram_avg"], 512)
        self.assertAlmostEqual(s["apps"][0]["active_min"], 3 * monitor.INTERVAL_S / 60)
        self.assertEqual(s["average"]["samples"], 3)
        self.assertEqual(s["savings"], [])


if __name__ == "__main__":
    unittest.main()
