"""Tests for policy/checks.py. Run: python -m unittest discover policy/tests"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import checks  # noqa: E402

LABELS = {"clear_below": 0.05, "leans_below": 0.20}


class Probability(unittest.TestCase):
    def test_poisson_known_values(self):
        self.assertAlmostEqual(checks.poisson_cdf(2.0, 0), math.exp(-2), places=12)
        self.assertAlmostEqual(checks.poisson_sf(2.0, 0), 1.0, places=12)
        self.assertAlmostEqual(checks.poisson_cdf(1.0, 1), 2 * math.exp(-1), places=12)

    def test_binomial_symmetry(self):
        self.assertAlmostEqual(checks.binom_sf(10, 0.5, 0), 1.0)
        self.assertAlmostEqual(checks.binom_sf(10, 0.5, 10), 0.5**10)

    def test_labels(self):
        self.assertEqual(checks.evidence_label(0.01, "worse", LABELS), "clearly worse")
        self.assertEqual(checks.evidence_label(0.10, "better", LABELS), "leans better")
        self.assertEqual(checks.evidence_label(0.40, "better", LABELS),
                         "consistent with normal variation")


class RateCheck(unittest.TestCase):
    def test_small_sample_leans_not_clear(self):
        # baseline 10%; 60 trials -> expected 6; 10 observed
        r = checks.rate_check(100, 1000, 10, 60, LABELS)
        self.assertAlmostEqual(r["expected"], 6.0)
        self.assertTrue(r["label"].startswith("leans better"))

    def test_large_sample_clear(self):
        r = checks.rate_check(100, 1000, 40, 600, LABELS)  # expected 60, observed 40
        self.assertEqual(r["label"], "clearly worse")

    def test_noise(self):
        r = checks.rate_check(100, 1000, 6, 60, LABELS)
        self.assertEqual(r["label"], "consistent with normal variation")


class Decomposition(unittest.TestCase):
    def test_factors_multiply_to_total(self):
        base = {"cost": 1000, "clicks": 50, "outcomes": 10}
        obs = {"cost": 1500, "clicks": 50, "outcomes": 6}
        r = checks.cost_decomposition(base, obs, LABELS)
        self.assertAlmostEqual(r["cpc_factor"] * r["rate_cost_factor"], r["total_factor"])


class ZeroOutcomeStop(unittest.TestCase):
    def test_unmatured_spend_never_stops(self):
        r = checks.zero_outcome_stop(2000, 0, 0, ceiling=300, multiple=3)
        self.assertEqual(r["decision"], "continue")

    def test_stops_at_three_times_ceiling(self):
        r = checks.zero_outcome_stop(1000, 900, 0, ceiling=300, multiple=3)
        self.assertEqual(r["decision"], "stop")
        self.assertAlmostEqual(r["p_zero_if_cost_at_ceiling"], math.exp(-3))

    def test_reports_days(self):
        r = checks.zero_outcome_stop(400, 0, 0, ceiling=300, multiple=3,
                                     daily_spend=100, days_elapsed=4, lag_days=10)
        self.assertEqual(r["day_stop_spend_reached"], 9)
        self.assertEqual(r["day_stop_spend_matured"], 19)


class Incremental(unittest.TestCase):
    def test_average_under_ceiling_but_marginal_over(self):
        base = {"spend": 3000, "outcomes": 20, "days": 30}   # 150 each
        test = {"spend": 4500, "outcomes": 22, "days": 30}   # 205 average
        r = checks.incremental(base, test, LABELS, "cpa", 400)
        self.assertLess(r["average_cost_test"], 400)
        self.assertAlmostEqual(r["marginal_cost"], 750)
        self.assertEqual(r["decision"], "return to lower level")

    def test_real_uplift_under_ceiling_kept(self):
        base = {"spend": 3000, "outcomes": 40, "days": 30}
        test = {"spend": 4000, "outcomes": 70, "days": 30}
        r = checks.incremental(base, test, LABELS, "cpa", 100)
        self.assertEqual(r["decision"], "keep higher level")

    def test_no_uplift_never_divides(self):
        r = checks.incremental({"spend": 100, "outcomes": 5, "days": 7},
                               {"spend": 150, "outcomes": 5, "days": 7}, LABELS, "cpa", 50)
        self.assertIsNone(r["marginal_cost"])
        self.assertEqual(r["decision"], "return to lower level")

    def test_roas_marginal(self):
        base = {"spend": 1000, "outcomes": 100, "days": 30, "value": 5000}
        test = {"spend": 2000, "outcomes": 140, "days": 30, "value": 7000}
        r = checks.incremental(base, test, LABELS, "roas", 3.0)
        self.assertAlmostEqual(r["marginal_roas"], 2.0)
        self.assertGreater(r["average_roas_test"], 3.0)
        self.assertEqual(r["decision"], "return to lower level")


class SampleAndDefaults(unittest.TestCase):
    def test_smallest_sample_monotone(self):
        n_small = checks.smallest_sample(0.10, 0.20, 0.05)
        n_big = checks.smallest_sample(0.10, 0.13, 0.05)
        self.assertLess(n_small, n_big)

    def test_default_spend_prefers_efficient_sustained(self):
        periods = [
            {"name": "short", "days": 10, "spend": 500, "outcomes": 20, "value": 5000},
            {"name": "low", "days": 30, "spend": 1500, "outcomes": 60, "value": 6000},
            {"name": "high", "days": 30, "spend": 3000, "outcomes": 80, "value": 9000},
        ]
        r = checks.default_spend(periods, "roas", 2.5, 28, 20)
        self.assertEqual(r["from_period"], "low")
        self.assertAlmostEqual(r["proposal_daily"], 50)
        self.assertAlmostEqual(r["next_step_daily"], 60)
        self.assertFalse(r["steps"][0]["meets_target"])  # marginal 2.0 < 2.5


class Resolution(unittest.TestCase):
    def test_presets_selected_from_facts(self):
        res = checks.resolve_policy("hue-therapy")
        self.assertEqual(res["presets"], ["lead_gen", "low_volume", "establish_baseline"])
        self.assertEqual(res["policy"]["budget_step"]["min_days_between_steps"], 14)

    def test_other_business_gets_other_presets(self):
        res = checks.resolve_policy("example-webshop")
        self.assertEqual(res["presets"], ["ecommerce", "scale"])
        self.assertEqual(res["policy"]["budget_step"]["min_days_between_steps"], 7)


if __name__ == "__main__":
    unittest.main()
