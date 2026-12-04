"""CPU-only tests. The 'GPU workload' is a sleeping Python process; telemetry is simulated."""
import json
import sys
import tempfile
import time
import unittest

from mirage import bench
from mirage.safety import Action, ApprovalError, Limits, evaluate, require_approval, run_guarded
from mirage.telemetry import Sample, SimulatedTelemetry, parse_smi


def s(temp, used=2000.0, total=8188.0):
    return Sample(temp, used, total, 50.0, 2400.0, None)


SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]
QUICK = [sys.executable, "-c", "pass"]
FAST = Limits(poll_s=0.02, max_runtime_s=30)


class Telemetry(unittest.TestCase):
    def test_parse_with_power_unavailable(self):
        self.assertEqual(parse_smi("43, 1900, 8188, 3, 2475, [N/A]"), Sample(43, 1900, 8188, 3, 2475, None))

    def test_parse_rejects_garbage(self):
        with self.assertRaises(ValueError):
            parse_smi("No devices were found")


class Evaluate(unittest.TestCase):
    L = Limits()

    def test_levels(self):
        self.assertIs(evaluate(s(60), self.L)[0], Action.OK)
        self.assertIs(evaluate(s(75), self.L)[0], Action.REDUCE)
        self.assertIs(evaluate(s(80), self.L)[0], Action.ABORT)

    def test_missing_telemetry_aborts(self):
        self.assertIs(evaluate(None, self.L)[0], Action.ABORT)
        self.assertIs(evaluate(s(None), self.L)[0], Action.ABORT)

    def test_vram_budget_aborts(self):
        self.assertIs(evaluate(s(50, used=7500), self.L)[0], Action.ABORT)


class RunGuarded(unittest.TestCase):
    def run_with(self, script, cmd=SLEEPER, limits=FAST):
        t0 = time.monotonic()
        r = run_guarded(cmd, limits, telemetry=SimulatedTelemetry(script))
        self.assertLess(time.monotonic() - t0, 20, "child was not killed promptly")
        return r

    def test_completes(self):
        r = self.run_with([s(45)], cmd=QUICK)
        self.assertEqual((r.status, r.returncode), ("completed", 0))

    def test_overheat_kills_child(self):
        r = self.run_with([s(45), s(60), s(81)])
        self.assertEqual(r.status, "aborted")
        self.assertIn("temperature", r.reason)
        self.assertEqual(r.max_temp_c, 81)
        self.assertIsNotNone(r.returncode)  # process is gone

    def test_telemetry_loss_kills_child(self):
        r = self.run_with([s(45), s(50), RuntimeError("nvidia-smi timed out")])
        self.assertEqual((r.status, r.reason), ("aborted", "required telemetry unavailable"))

    def test_timeout_kills_child(self):
        r = self.run_with([s(45)], limits=Limits(poll_s=0.02, max_runtime_s=0.3))
        self.assertEqual(r.status, "aborted")
        self.assertIn("timeout", r.reason)

    def test_reduce_is_flagged_then_abort(self):
        r = self.run_with([s(45), s(76), s(80)])
        self.assertTrue(r.reduce_triggered)
        self.assertEqual(r.status, "aborted")

    def test_refuses_to_start_hot_or_blind(self):
        hot = Limits(poll_s=0.01, cooldown_timeout_s=0.05)
        self.assertEqual(self.run_with([s(70)], limits=hot).status, "refused")
        self.assertEqual(self.run_with([RuntimeError("no gpu")]).status, "refused")

    def test_waits_for_cooldown(self):
        r = self.run_with([s(70), s(60), s(50), s(50)], cmd=QUICK)
        self.assertEqual(r.status, "completed")


class Approval(unittest.TestCase):
    def test_non_interactive_refused(self):
        with self.assertRaises(ApprovalError):
            require_approval("EXP-001", "x", ask=lambda _: "EXP-001", interactive=False)

    def test_wrong_answer_refused(self):
        with self.assertRaises(ApprovalError):
            require_approval("EXP-001", "x", ask=lambda _: "yes", interactive=True)

    def test_exact_id_approves(self):
        require_approval("EXP-001", "x", ask=lambda _: " EXP-001 ", interactive=True)


class RunArgs(unittest.TestCase):
    """Only invalid argument lists: these return before approval and never start a process."""

    def test_bad_timeouts_rejected(self):
        from mirage.__main__ import main
        for opts in (["--timeout", "99999"], ["--timeout", "0"], ["--timeout", "x"], ["--other", "5"]):
            self.assertEqual(main(["run", "EXP-T", *opts, "--", "cmd"]), 2, opts)
        self.assertEqual(main(["run", "EXP-T", "--timeout", "60", "--"]), 2)  # no command


class Bench(unittest.TestCase):
    def test_summarize(self):
        self.assertEqual(bench.summarize([3, 1, 2])["median"], 2)
        self.assertEqual(bench.summarize([5])["q1"], 5)

    def test_record_keeps_raw_and_environment(self):
        with tempfile.TemporaryDirectory() as d:
            data = json.loads(bench.record("EXP-T", {"frame_ms": [1.0, 2.0]}, out_dir=d).read_text())
        self.assertEqual(data["raw"]["frame_ms"], [1.0, 2.0])
        self.assertIn("python", data["environment"])


if __name__ == "__main__":
    unittest.main()
