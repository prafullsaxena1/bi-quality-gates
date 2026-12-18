import datetime as dt
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bi_quality_gates import gates  # noqa: E402
import make_sample  # noqa: E402
import run_daily  # noqa: E402

CFG = dict(run_daily.CFG)
END = dt.date(2026, 12, 18)


class GatesTest(unittest.TestCase):
    def setUp(self):
        self.clean = make_sample.build(END)
        self.control = round(sum(float(r["revenue"]) for r in self.clean), 2)

    def results(self, rows, control=None):
        return {g["name"]: g for g in gates.run_all(rows, dict(CFG, control_total=control))}

    def test_clean_feed_passes_every_gate(self):
        res = self.results(self.clean, self.control)
        self.assertEqual({g["status"] for g in res.values()}, {"PASS"})

    def test_each_defect_is_caught_by_its_gate(self):
        res = self.results(make_sample.dirty(self.clean), self.control)
        for name in ("duplicate_keys", "numeric_fields", "no_negative_values", "required_fields", "date_continuity"):
            self.assertEqual(res[name]["status"], "FAIL", name)
        self.assertEqual(res["duplicate_keys"]["count"], 1)
        self.assertEqual(res["date_continuity"]["count"], 1)

    def test_control_total_mismatch_fails(self):
        self.assertEqual(self.results(self.clean, self.control * 1.05)["control_total"]["status"], "FAIL")

    def test_row_count_gate(self):
        self.assertEqual(self.results(self.clean[:10], None)["row_count"]["status"], "FAIL")

    def test_daily_expectation(self):
        self.assertTrue(run_daily.run(END)["expectation_met"])

    def test_sample_is_deterministic(self):
        self.assertEqual(make_sample.build(END), make_sample.build(END))


if __name__ == "__main__":
    unittest.main()
