"""Clean data dictionary and public copy without links, usernames or original IDs."""
import numpy as np
import pandas as pd
from clean import BINARY, NOMINAL, NUMERIC, ORDINAL, OUT, RHYTHM, ROOT, TARGET

MEAN = {"issues_total": "Open and closed issues", "account_age_years": "Years from owner account creation to collection", "active_days": "Whole days from creation to last push; 0 if negative",
 "main_language_group": "Main language: nine most common, other, none", "license_group": "MIT, other, none", "readme_level": "README words: none 0, short 1-50, medium 51-300, long over 300",
 "night_commit_share": "Share of owner commits from 00:00 to 03:59 local time", "weekend_commit_share": "Share of owner commits on Friday and Saturday", "office_hour_share": "Share of owner commits from 10:00 to 17:59 local time",
 "main_time_block": "Six-hour block with most owner commits: night 0-5, morning 6-11, afternoon 12-17, evening 18-23", TARGET: "Main purpose of the repository; see annotation guide", "label_confidence": "sure or unsure, as marked by the AI draft",
 "label_source": "How the label was made", "record_id": "Row ID"}
UNIT = {"size_kb": "KB", "readme_words": "words", "description_words": "words", "account_age_years": "years", "active_days": "days"}


def main():
    D = pd.read_csv(OUT / "dataset_all.csv")
    raw = pd.read_csv(ROOT / "docs/data_dictionary.csv").set_index("column")["meaning"]
    kind = {**{c: "numeric" for c in NUMERIC + RHYTHM[:3]}, **{c: "nominal" for c in NOMINAL + RHYTHM[3:] + [TARGET, "label_source"]}, **{c: "binary" for c in BINARY}, **{c: "ordinal" for c in ORDINAL + ["label_confidence"]}, "record_id": "identifier"}
    rows = []
    for c in D:
        s = D[c]
        rng = "R0001-R1500" if c == "record_id" else f"{s.min():g} to {s.max():g}" if kind[c] in ("numeric", "binary") else "; ".join(sorted(s.dropna().unique()))
        gap = "owner has under 20 commits" if c in RHYTHM else "README in an unread format" if c in ("readme_words", "readme_level") else "none"
        rows.append((c, kind[c], UNIT.get(c, "share, 0 to 1" if c in RHYTHM[:3] else "0 = no, 1 = yes" if kind[c] == "binary" else "count" if kind[c] == "numeric" else ""), rng, int(s.isna().sum()), "empty: " + gap if s.isna().any() else "no missing", MEAN.get(c, raw.get(c))))
    dd = pd.DataFrame(rows, columns=["column", "type", "unit_or_code", "range_or_values", "missing", "missing_value_code", "meaning"])
    assert dd["meaning"].notna().all()
    dd.to_csv(ROOT / "docs/data_dictionary_clean.csv", index=False)
    P = D.sample(frac=1).reset_index(drop=True)  # no seed on purpose: the order must not be recoverable
    P["record_id"] = [f"P{i:04d}" for i in range(1, len(P) + 1)]
    for c in ("owner_followers", "owner_public_repos"):
        P[c] = pd.cut(P[c], [-1, 0, 9, 99, np.inf], labels=["0", "1-9", "10-99", "100+"])
    (ROOT / "data/release").mkdir(exist_ok=True)
    P.to_csv(ROOT / "data/release/bd_reporhythm_public.csv", index=False)
    print("dictionary", dd.shape, "public", P.shape)


if __name__ == "__main__":
    main()
