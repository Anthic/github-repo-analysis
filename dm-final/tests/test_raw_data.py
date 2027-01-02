"""Checks on the raw data. Run: python -m unittest discover -s tests -v"""
import json, sys, unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from export_raw import COLUMNS, MAIN


class RawData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = [json.loads(l) for l in (MAIN / "main_repos.jsonl").read_text(encoding="utf-8").splitlines() if l]
        cls.csv = pd.read_csv(MAIN / "raw_repos.csv")
        cls.xl = pd.read_excel(MAIN / "raw_dataset.xlsx", sheet_name=None)

    def test_minimum_size(self):
        self.assertGreaterEqual(len(self.src), 1000)

    def test_one_repo_per_owner(self):
        self.assertTrue(self.csv["repo_id"].is_unique)
        self.assertTrue(self.csv["owner_id"].is_unique)

    def test_rows_survive_export(self):
        self.assertEqual(len(self.src), len(self.csv))
        self.assertEqual(len(self.src), len(self.xl["raw_repos"]))
        self.assertEqual(sum(len(r["commits"]) for r in self.src), len(self.xl["raw_commits"]))
        self.assertEqual(sum(len(r["owner_activity"]["commits"]) for r in self.src if r["owner_activity"]),
                         len(self.xl["raw_owner_commits"]))

    def test_nulls_kept_exactly(self):
        for name, *_ in COLUMNS:
            if name in self.src[0]:
                want = sum(r[name] is None for r in self.src)
                self.assertEqual(want, self.csv[name].isna().sum(), name)
                self.assertEqual(want, self.xl["raw_repos"][name].isna().sum(), name)

    def test_nulls_only_where_documented(self):
        for name, _, _, empty, _ in COLUMNS:
            if empty == "never":
                self.assertEqual(0, self.csv[name].isna().sum(), name)

    def test_provenance_present(self):
        self.assertTrue(self.csv["collected_at"].notna().all())
        self.assertTrue(self.csv["url"].str.startswith("https://github.com/").all())

    def test_counts_are_sane(self):
        num = self.csv[[c[0] for c in COLUMNS if c[1] == "numeric"]]
        self.assertTrue((num.fillna(0) >= 0).all().all())
        self.assertTrue((self.csv["commits_fetched"] <= 100).all())
        self.assertTrue((self.csv["commits_fetched"] <= self.csv["commit_count"]).all())

    def test_no_email_or_token(self):
        text = (MAIN / "main_repos.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("github_pat_", text)
        self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.\w{2,}")


if __name__ == "__main__":
    unittest.main()
