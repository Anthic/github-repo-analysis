"""Checks on the public copy and the clean dictionary."""
import unittest
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]


class Release(unittest.TestCase):
    def setUp(self):
        self.p = pd.read_csv(ROOT / "data/release/bd_reporhythm_public.csv")
        self.a = pd.read_csv(ROOT / "data/processed/dataset_all.csv")

    def test_no_link_to_private_ids(self):
        self.assertFalse(set(self.p.record_id) & set(self.a.record_id))
        self.assertFalse({"repo", "url", "repo_id", "owner_id"} & set(self.p.columns))
        self.assertNotIn("github.com", self.p.to_csv())

    def test_same_content(self):
        self.assertEqual(len(self.a), len(self.p))
        self.assertEqual(self.a.repo_purpose.value_counts().to_dict(), self.p.repo_purpose.value_counts().to_dict())

    def test_dictionary_covers_every_column(self):
        d = pd.read_csv(ROOT / "docs/data_dictionary_clean.csv")
        self.assertEqual(list(self.a.columns), list(d.column))
        self.assertTrue(d.meaning.notna().all())


if __name__ == "__main__":
    unittest.main()
