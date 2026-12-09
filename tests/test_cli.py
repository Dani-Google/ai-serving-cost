"""Tests for the Python CLI and the math it mirrors.

Run from the repository root:

    python3 -m unittest discover -s tests

No network, no install: every case runs `aiservingcost.py` in a subprocess, the
way a user does, or imports the module to pin the clamping contract the README
describes.
"""

import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "aiservingcost.py"
sys.path.insert(0, str(ROOT))
import aiservingcost  # noqa: E402


def run(*args):
    """Run the CLI with args and return (exit code, stdout, stderr)."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


class ReadmeExample(unittest.TestCase):
    def test_default_output_matches_readme(self):
        code, out, _ = run()
        self.assertEqual(code, 0)
        self.assertIn("Cost/request", out)
        self.assertIn("$0.051500", out)
        self.assertIn("Monthly bill", out)
        self.assertIn("$30,900.00", out)
        self.assertIn("Monthly input-cache savings", out)
        self.assertIn("$5,400.00", out)

    def test_json_output(self):
        code, out, _ = run("--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["Cost/request"], "$0.051500")
        self.assertEqual(data["Monthly bill"], "$30,900.00")
        self.assertEqual(data["Monthly input-cache savings"], "$5,400.00")


class CostMath(unittest.TestCase):
    def test_cost_request_defaults(self):
        self.assertAlmostEqual(
            aiservingcost.request_cost(10_000, 500, 3, 15, 0.3, 0.0005),
            0.0515,
        )

    def test_cost_request_no_cache(self):
        self.assertAlmostEqual(
            aiservingcost.request_cost(10_000, 500, 3, 15, 0.0, 0.0005),
            0.0695,
        )

    def test_token_cost(self):
        self.assertAlmostEqual(aiservingcost.token_cost(1_000_000, 3), 3.0)

    def test_token_cost_zero(self):
        self.assertEqual(aiservingcost.token_cost(0, 3), 0.0)

    def test_monthly_bill(self):
        self.assertAlmostEqual(aiservingcost.monthly_bill(0.0515, 20_000), 30_900.0)


class ClampContract(unittest.TestCase):
    def test_cache_share_above_one_clamps_to_one(self):
        self.assertAlmostEqual(
            aiservingcost.request_cost(10_000, 500, 3, 15, 1.5, 0.0005),
            0.0080,
        )

    def test_cache_share_below_zero_clamps_to_zero(self):
        self.assertAlmostEqual(
            aiservingcost.request_cost(10_000, 500, 3, 15, -0.5, 0.0005),
            0.0695,
        )

    def test_cache_savings_above_one_clamps_to_full_input_cost(self):
        self.assertAlmostEqual(aiservingcost.cache_savings(100_000, 3, 2.0), 0.3)

    def test_cache_savings_below_zero_clamps_to_zero(self):
        self.assertAlmostEqual(aiservingcost.cache_savings(100_000, 3, -1.0), 0.0)

    def test_zero_cache_share_no_savings(self):
        self.assertAlmostEqual(aiservingcost.cache_savings(100_000, 3, 0.0), 0.0)


class NegativeInputs(unittest.TestCase):
    """Library functions must reject negative inputs instead of billing negative money."""

    def test_token_cost_rejects_negative_tokens(self):
        with self.assertRaises(ValueError):
            aiservingcost.token_cost(-50_000, 3)

    def test_token_cost_rejects_negative_rate(self):
        with self.assertRaises(ValueError):
            aiservingcost.token_cost(50_000, -3)

    def test_request_cost_rejects_negative_input_tokens(self):
        with self.assertRaises(ValueError):
            aiservingcost.request_cost(-10_000, 500, 3, 15, 0.3, 0.0005)

    def test_request_cost_rejects_negative_per_request_fee(self):
        with self.assertRaises(ValueError):
            aiservingcost.request_cost(10_000, 500, 3, 15, 0.3, -0.0005)

    def test_positive_inputs_still_work(self):
        self.assertAlmostEqual(aiservingcost.token_cost(50_000, 3), 0.15)


if __name__ == "__main__":
    unittest.main()
