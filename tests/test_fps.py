"""CPU-only tests for frame-time summaries (synthetic PresentMon rows; PresentMon is never run)."""
import unittest

from mirage.fps import summarize_frames


def row(ms, gpu, ftype="Application", shown="NA"):
    return {"Application": "game.exe", "FrameType": ftype, "MsBetweenAppStart": str(ms),
            "MsGPUBusy": str(gpu), "DisplayedTime": str(shown), "MsPCLatency": "NA"}


class Summary(unittest.TestCase):
    def test_gpu_bound(self):
        s = summarize_frames([row(10, 9.5, shown=10)] * 100)
        self.assertEqual((s["rendered_fps"], s["bottleneck"]), (100.0, "GPU"))
        self.assertIsNone(s["pc_latency_ms"])  # 'NA' column handled

    def test_cpu_bound(self):
        self.assertEqual(summarize_frames([row(10, 4)] * 50)["bottleneck"], "CPU")

    def test_generated_frames_not_counted_as_rendered(self):
        rows = [row(20, 19, shown=10), row(0, 0, ftype="Generated", shown=10)] * 50
        s = summarize_frames(rows)
        self.assertEqual(s["rendered_fps"], 50.0)
        self.assertEqual(s["displayed_fps"], 100.0)
        self.assertEqual(s["frame_types"], {"Application": 50, "Generated": 50})

    def test_one_percent_low_uses_slowest_frames(self):
        s = summarize_frames([row(10, 9)] * 99 + [row(50, 9)])
        self.assertEqual(s["one_percent_low_fps"], 20.0)

    def test_displayed_p99_catches_on_screen_hitch(self):
        s = summarize_frames([row(10, 9, shown=10)] * 99 + [row(10, 9, shown=80)])
        self.assertEqual(s["displayed_p99_ms"], 80.0)

    def test_empty(self):
        self.assertIn("error", summarize_frames([]))


if __name__ == "__main__":
    unittest.main()
