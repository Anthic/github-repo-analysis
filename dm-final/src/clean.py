"""Raw data -> quality audit, cleaned dataset, fixed train/test split.

Usage: python src/clean.py [--labels data/interim/labels/labels_v1.csv]
Raw files are only read. Missing values that need a statistic (such as a median)
are left empty here and filled inside the model pipeline, from training data only.
"""
import argparse, json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
MAIN, OUT = ROOT / "data/raw/main", ROOT / "data/processed"
SEED, MIN_COMMITS = 20261229, 20
TARGET = "repo_purpose"
RHYTHM = ["night_commit_share", "weekend_commit_share", "office_hour_share", "main_time_block"]
NUMERIC = ["size_kb", "commit_count", "language_count", "root_entries", "readme_words", "description_words",
           "stars", "forks", "issues_total", "pull_requests", "branches", "topics", "distinct_authors_fetched",
           "owner_public_repos", "owner_followers", "account_age_years", "active_days"]
NOMINAL = ["main_language_group", "license_group"]
BINARY = ["has_readme", "has_description", "has_homepage", "has_ci", "has_tests"]
ORDINAL = ["readme_level"]


def local_times(raw):
    """Clock time where the author worked. A commit stored in UTC (web editor, servers) is moved to UTC+6."""
    t = pd.to_datetime(raw.str[:19])
    return t.where(~raw.str.endswith(("Z", "+00:00")), t + pd.Timedelta(hours=6))


def rhythm(owner_commits):
    d = owner_commits.copy()
    t = local_times(d["author_date"])
    h, wd = t.dt.hour, t.dt.dayofweek
    d["night"], d["weekend"], d["office"] = h < 4, wd.isin([4, 5]), h.between(10, 17)
    d["block"] = pd.cut(h, [-1, 5, 11, 17, 23], labels=["night", "morning", "afternoon", "evening"]).astype(str)
    g = d.groupby("record_id")
    r = pd.DataFrame({"n": g.size(), "night_commit_share": g["night"].mean(), "weekend_commit_share": g["weekend"].mean(),
                      "office_hour_share": g["office"].mean(), "main_time_block": g["block"].agg(lambda s: s.value_counts().index[0])})
    r.loc[r["n"] < MIN_COMMITS, RHYTHM] = np.nan
    return r[RHYTHM]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default="data/interim/labels/labels_v1.csv")
    a = ap.parse_args()
    R = pd.read_csv(MAIN / "raw_repos.csv")
    A, C = pd.read_csv(MAIN / "raw_owner_commits.csv"), pd.read_csv(MAIN / "raw_commits.csv")
    L = pd.read_csv(ROOT / a.labels)
    ts = {c: pd.to_datetime(R[c], utc=True) for c in ("created_at", "pushed_at", "owner_created_at", "collected_at")}
    audit = []

    def note(kind, issue, n, action):
        audit.append({"type": kind, "issue": issue, "rows": int(n), "action_and_reason": action})

    note("duplicate", "same repository or owner twice", R["repo_id"].duplicated().sum() + R["owner_id"].duplicated().sum(), "none found")
    note("missing", "license", R["license"].isna().sum(), "own category 'none': no licence is information, not an error")
    note("missing", "main_language", R["main_language"].isna().sum(), "own category 'none'")
    note("missing", "description_words", R["description_words"].isna().sum(), "0 words: there is no description; has_description keeps the difference")
    nr = R["readme_words"].isna() & ~R["has_readme"]
    note("missing", "readme_words, no README", nr.sum(), "0 words: there is no README")
    note("missing", "readme_words, README in an unread format", (R["readme_words"].isna() & R["has_readme"]).sum(), "left empty; median of training rows inside the pipeline")
    note("inconsistency", "last push earlier than creation (likely import or transfer)", (ts["pushed_at"] < ts["created_at"]).sum(), "active_days set to 0")
    note("inconsistency", "repository older than owner account", (ts["created_at"] < ts["owner_created_at"]).sum(), "kept; account age uses the account date only")
    note("noise", "size reported as 0 KB", (R["size_kb"] == 0).sum(), "kept: GitHub rounds very small repositories down")
    note("noise", "commit times stored in UTC (owner commits)", A["author_date"].str.endswith(("Z", "+00:00")).sum(), "moved to UTC+6; count is commits, not repositories")

    X = R[["record_id"]].copy()
    for c in ["size_kb", "commit_count", "language_count", "root_entries", "stars", "forks", "pull_requests", "branches",
              "topics", "distinct_authors_fetched", "owner_public_repos", "owner_followers"] + BINARY:
        X[c] = R[c]
    X["issues_total"] = R["open_issues"] + R["closed_issues"]
    X["description_words"] = R["description_words"].fillna(0)
    X["readme_words"] = R["readme_words"].mask(nr, 0)
    X["account_age_years"] = ((ts["collected_at"] - ts["owner_created_at"]).dt.days / 365.25).round(2)
    X["active_days"] = (ts["pushed_at"] - ts["created_at"]).dt.days.clip(lower=0)
    top = R["main_language"].value_counts().head(9).index
    X["main_language_group"] = R["main_language"].where(R["main_language"].isin(top), "other").mask(R["main_language"].isna(), "none")
    X["license_group"] = R["license"].where(R["license"].isin(["MIT"]), "other").mask(R["license"].isna(), "none")
    X["readme_level"] = pd.cut(X["readme_words"], [-1, 0, 50, 300, np.inf], labels=["none", "short", "medium", "long"]).astype(object)
    for c in BINARY:
        X[c] = X[c].astype(int)
    X = X.merge(rhythm(A), left_on="record_id", right_index=True, how="left")
    note("missing", f"work rhythm: owner has under {MIN_COMMITS} commits", X["night_commit_share"].isna().sum(), "left empty: a share from a few commits is not reliable")
    for c in NUMERIC:
        q1, q3 = X[c].quantile([.25, .75])
        note("outlier", c, ((X[c] < q1 - 1.5 * (q3 - q1)) | (X[c] > q3 + 1.5 * (q3 - q1))).sum(), "kept: real projects; log scale in the linear model")
    note("reduction", "readme_bytes, watchers, open/closed issues, tags, releases and others", 0, "not used: duplicate another column or nearly constant")

    X = X.merge(L[["record_id", "label", "confidence", "label_source"]].rename(columns={"label": TARGET, "confidence": "label_confidence"}), on="record_id", validate="1:1")
    unk = X[TARGET] == "CANNOT_TELL"
    note("label", "purpose could not be told", unk.sum(), "removed from the modelling set, kept in dataset_all.csv")
    cols = ["record_id"] + NUMERIC + NOMINAL + BINARY + ORDINAL + RHYTHM + [TARGET, "label_confidence", "label_source"]
    X = X[cols]
    M = X[~unk].reset_index(drop=True)
    tr, te = train_test_split(M, test_size=.2, random_state=SEED, stratify=M[TARGET])
    OUT.mkdir(exist_ok=True)
    X.to_csv(OUT / "dataset_all.csv", index=False)
    M.to_csv(OUT / "dataset.csv", index=False)
    tr.sort_values("record_id").to_csv(OUT / "train.csv", index=False)
    te.sort_values("record_id").to_csv(OUT / "test.csv", index=False)
    pd.DataFrame(audit).to_csv(ROOT / "docs/quality_audit.csv", index=False)
    print("raw", len(R), "-> modelling", len(M), "train", len(tr), "test", len(te), "| features", len(cols) - 4)
    print(pd.DataFrame(audit).to_string(index=False, max_colwidth=62))


if __name__ == "__main__":
    main()
