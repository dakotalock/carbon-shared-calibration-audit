from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import json
import unittest

from audit import solve


def report(reading, loading, radius):
    return dict(reading=reading, loading=loading, radius=radius)


class TestAudit(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(Path(__file__).with_name("example.json").read_text())
        self.reports = self.spec["quantities"]["captured_and_stored"]["reports"]

    def test_demo_and_endpoints(self):
        r = solve(self.spec)
        self.assertEqual(r["status"], "unresolved")
        self.assertEqual((r["low"]["net"], r["high"]["net"]), (-5, 17))
        self.assertEqual(r["low"]["quantities"]["captured_and_stored"], 89)
        self.assertEqual(r["high"]["quantities"]["captured_and_stored"], 111)
        self.assertEqual(r["nonpassing_bias"], [5, 10])
        self.assertEqual(r["compatible_anchor_readings"], [-11, 11])
        self.assertEqual(r["noncertifying_compatible_readings"], [4, 11])

    def test_redundant_repeat(self):
        want = solve(self.spec)
        self.reports.extend([self.reports[0]] * 8)
        self.assertEqual(solve(self.spec), want)

    def test_differential_method(self):
        self.reports.append(report(100, -1, 1))
        r = solve(self.spec)
        self.assertEqual(r["bias"], [-1, 1])
        self.assertEqual((r["low"]["net"], r["high"]["net"]), (5, 7))
        self.assertEqual(r["status"], "above")

    def test_common_error_cancels_in_difference(self):
        self.spec["quantities"]["emissions"] = {
            "weight": -1, "reports": [report(94, 1, 1)]
        }
        r = solve(self.spec)
        self.assertEqual((r["low"]["net"], r["high"]["net"]), (4, 8))

    def test_report_conflict(self):
        self.reports.append(report(103, 1, 1))
        self.assertEqual(solve(self.spec), {"status": "inconsistent"})

    def test_fractional_interior_extremum_and_singleton_bad_set(self):
        self.spec["threshold"] = "11/2"
        self.reports.append(report(101, -1, 1))
        r = solve(self.spec)
        self.assertEqual(r["low"]["bias"], Q(-1, 2))
        self.assertEqual(r["low"]["net"], Q(11, 2))
        self.assertEqual(r["nonpassing_bias"], [Q(-1, 2)]*2)
        self.assertEqual(r["noncertifying_compatible_readings"], [Q(-3, 2), Q(1, 2)])

    def test_anchor_rule_matches_recomputed_ledger_on_grid(self):
        plan = solve(self.spec)
        valid, bad = plan["compatible_anchor_readings"], plan["noncertifying_compatible_readings"]
        for i in range(-50, 51):
            z = Q(i, 4)
            patched = deepcopy(self.spec)
            patched["bias"] = [max(-10, z-1), min(10, z+1)]
            if valid[0] <= z <= valid[1]:
                self.assertEqual(solve(patched)["status"] == "above",
                                 not bad[0] <= z <= bad[1])
            else:
                self.assertGreater(*patched["bias"])

    def test_invalid_radii(self):
        self.reports[0]["radius"] = -1
        with self.assertRaisesRegex(ValueError, "negative report radius"):
            solve(self.spec)


if __name__ == "__main__":
    unittest.main()
