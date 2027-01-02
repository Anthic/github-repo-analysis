"""Checks on the cleaned data. Run: python -m unittest discover -s tests"""
import sys, unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from clean import NUMERIC, OUT, RHYTHM, TARGET, local_times


class Processed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.d, cls.tr, cls.te = [pd.read_csv(OUT / f"{n}.csv") for n in ("dataset_all", "dataset", "train", "test")]

    def test_split_has_no_overlap(self):
        self.assertFalse(set(self.tr.record_id) & set(self.te.record_id))
        self.assertEqual(set(self.d.record_id), set(self.tr.record_id) | set(self.te.record_id))

    def test_size_and_labels(self):
        self.assertGreaterEqual(len(self.d), 1000)
        self.assertEqual({"ENGINEERED", "LEARNING", "SHOWCASE_OTHER"}, set(self.d[TARGET]))

    def test_no_identifiers(self):
        self.assertFalse({"repo", "url", "owner_id", "repo_id"} & set(self.a.columns))

    def test_ranges(self):
        self.assertTrue((self.d[NUMERIC].fillna(0) >= 0).all().all())
        for c in RHYTHM[:3]:
            self.assertTrue(self.d[c].dropna().between(0, 1).all())

    def test_time_conversion(self):
        got = local_times(pd.Series(["2026-01-01T20:00:00Z", "2026-01-01T02:00:00+06:00"]))
        self.assertEqual([2, 2], list(got.dt.hour))

    def test_label_source_is_stated(self):
        self.assertTrue(self.a["label_source"].notna().all())


if __name__ == "__main__":
    unittest.main()
