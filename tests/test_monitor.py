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

    def test_gains_only_against_measured_native(self):
        def cap(label, fps, shown=None):
            return {"process": "aces.exe", "label": label, "rendered_fps": fps, "displayed_fps": shown}
        g = monitor.measured_gains([cap("native", 60), cap("native", 62), cap("dlss-perf", 90),
                                    cap("framegen", 61, 118), {"process": "x.exe", "label": "dlss",
                                                                "rendered_fps": 99, "displayed_fps": None}])
        by = {x["label"]: x for x in g}
        self.assertEqual(set(by), {"dlss-perf", "framegen"})  # x.exe has no native run: no claim
        self.assertEqual(by["dlss-perf"]["rendered_x"], round(90 / 61, 2))
        self.assertEqual((by["framegen"]["rendered_x"], by["framegen"]["displayed_x"]),
                         (round(61 / 61, 2), round(118 / 61, 2)))

    def test_broken_session_file_ignored(self):
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "EXP-002-bad.json").write_text("{not json")
            self.assertEqual(monitor.game_sessions(d), [])


if __name__ == "__main__":
    unittest.main()
