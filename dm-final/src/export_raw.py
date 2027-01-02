"""Turn data/raw/main/main_repos.jsonl into one raw Excel workbook plus CSV copies.

Nothing is cleaned, filled or removed. A value GitHub did not have stays empty
(empty cell in Excel, empty field in CSV, NaN in pandas).

Usage: python src/export_raw.py
"""
import csv, json
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "data" / "raw" / "main"

# name, type, unit, null meaning, meaning
COLUMNS = [
 ("record_id","identifier","","never","Row ID, R0001 onwards, in collection order"),
 ("batch","provenance","","never","Collection batch"),
 ("draw","provenance","","never","Position in the fixed random order of users"),
 ("source","provenance","","never","Where the record came from"),
 ("collector","provenance","","never","Script and version that collected it"),
 ("collected_at","provenance","UTC","never","Time of collection"),
 ("repo_id","identifier","","never","GitHub repository ID"),
 ("repo","identifier","","never","owner/name (PRIVATE, not for release)"),
 ("url","identifier","","never","Repository link (PRIVATE, not for release)"),
 ("owner_id","identifier","","never","GitHub user ID (PRIVATE, not for release)"),
 ("owner_created_at","datetime","UTC","never","Owner account creation time"),
 ("owner_public_repos","numeric","count","never","Owner's public, non-fork repositories"),
 ("owner_followers","numeric","count","not returned","Owner's followers"),
 ("owner_following","numeric","count","not returned","Accounts the owner follows"),
 ("created_at","datetime","UTC","never","Repository creation time"),
 ("pushed_at","datetime","UTC","no push recorded","Last push time"),
 ("size_kb","numeric","KB","not returned","Repository size on GitHub"),
 ("stars","numeric","count","never","Stars"),
 ("forks","numeric","count","never","Forks"),
 ("watchers","numeric","count","never","Watchers"),
 ("open_issues","numeric","count","never","Open issues"),
 ("closed_issues","numeric","count","never","Closed issues"),
 ("pull_requests","numeric","count","never","Pull requests, any state"),
 ("releases","numeric","count","never","Releases"),
 ("branches","numeric","count","not returned","Branches"),
 ("tags","numeric","count","not returned","Tags"),
 ("topics","numeric","count","never","Topics set by the owner"),
 ("commit_count","numeric","count","never","Commits on the default branch"),
 ("commits_fetched","numeric","count","never","Commit times collected, newest first, at most 100"),
 ("distinct_authors_fetched","numeric","count","never","Distinct linked authors in the fetched commits; all unlinked authors count as one"),
 ("language_count","numeric","count","never","Programming languages detected"),
 ("root_entries","numeric","count","file list not returned","Files and folders in the top level"),
 ("readme_words","numeric","words","no README in a supported name, or text not readable","Words in the README"),
 ("readme_bytes","numeric","bytes","no README in a supported name","README size"),
 ("description_words","numeric","words","no description","Words in the repository description"),
 ("main_language","nominal","","no language detected","Main programming language"),
 ("license","nominal","","no licence file detected","SPDX licence ID; NOASSERTION = licence file not recognised"),
 ("languages","text","bytes","never","All languages with bytes, as JSON"),
 ("has_readme","binary","true/false","never","README in the top level"),
 ("has_description","binary","true/false","never","Description set"),
 ("has_homepage","binary","true/false","never","Homepage link set"),
 ("has_ci","binary","true/false","never","GitHub Actions workflow present"),
 ("has_tests","binary","true/false","file list not returned","Test folder in the top level"),
 ("is_archived","binary","true/false","never","Archived by the owner"),
 ("is_template","binary","true/false","never","Marked as a template"),
 ("has_issues_enabled","binary","true/false","never","Issues switched on"),
 ("has_wiki_enabled","binary","true/false","never","Wiki switched on"),
 ("owner_repos_scanned","numeric","count","could not be fetched","Owner repositories used for owner commit times, at most 20"),
 ("owner_commits_fetched","numeric","count","could not be fetched","Owner commit times collected, at most 100 per repository"),
]


def frames():
    rows = [json.loads(l) for l in (MAIN / "main_repos.jsonl").open(encoding="utf-8")]
    repos, commits, activity = [], [], []
    for i, r in enumerate(rows, 1):
        rid, oa = f"R{i:04d}", r["owner_activity"]
        flat = {c[0]: r.get(c[0]) for c in COLUMNS}
        flat.update(record_id=rid, languages=json.dumps(r["languages"], ensure_ascii=False),
                    owner_repos_scanned=oa["repos_scanned"] if oa else None,
                    owner_commits_fetched=len(oa["commits"]) if oa else None)
        repos.append(flat)
        commits += [{"record_id": rid, **c} for c in r["commits"]]
        activity += [{"record_id": rid, "same_repo": c["repo_id"] == r["repo_id"], "author_date": c["author_date"]}
                     for c in (oa["commits"] if oa else [])]
    R = pd.DataFrame(repos, columns=[c[0] for c in COLUMNS])
    for name, kind, *_ in COLUMNS:
        if kind == "numeric":
            R[name] = R[name].astype("Int64")
    return R, pd.DataFrame(commits), pd.DataFrame(activity)


def main():
    R, C, A = frames()
    D = pd.DataFrame(COLUMNS, columns=["column", "type", "unit", "empty_means", "meaning"])
    N = pd.DataFrame({"column": R.columns, "rows": len(R), "null_count": R.isna().sum().values})
    N["null_percent"] = (100 * N["null_count"] / len(R)).round(1)
    N["distinct_values"] = [R[c].nunique() for c in R.columns]
    about = pd.DataFrame([
        ("Dataset", "BD-RepoRhythm, raw data"), ("Rows in raw_repos", len(R)),
        ("Columns in raw_repos", len(R.columns)), ("Rows in raw_commits", len(C)),
        ("Rows in raw_owner_commits", len(A)),
        ("First collected (UTC)", R["collected_at"].min()), ("Last collected (UTC)", R["collected_at"].max()),
        ("Empty cell", "GitHub had no value. Nothing was filled in. See data_dictionary, column empty_means."),
        ("Cleaning", "None. Cleaning happens later, in data/interim and data/processed."),
        ("Private", "Contains usernames and links. Do not publish or commit this file."),
        ("Label", "repo_purpose is not here. It comes from human annotators.")], columns=["item", "value"])
    sheets = {"about": about, "raw_repos": R, "null_summary": N, "data_dictionary": D, "raw_commits": C, "raw_owner_commits": A}
    with pd.ExcelWriter(MAIN / "raw_dataset.xlsx", engine="openpyxl") as x:
        for name, df in sheets.items():
            df.to_excel(x, sheet_name=name, index=False)
            ws = x.sheets[name]
            ws.freeze_panes = "B2" if name == "raw_repos" else "A2"
            if name != "about":
                ws.auto_filter.ref = ws.dimensions
            for i, col in enumerate(df.columns, 1):
                h = ws.cell(1, i)
                h.font, h.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A5F")
                h.alignment = Alignment(vertical="center")
                longest = max([len(str(col)) + 3] + [len(str(v)) for v in df[col].head(300) if pd.notna(v)])
                ws.column_dimensions[get_column_letter(i)].width = min(longest + 2, 60)
    R.to_csv(MAIN / "raw_repos.csv", index=False)
    C.to_csv(MAIN / "raw_commits.csv", index=False)
    A.to_csv(MAIN / "raw_owner_commits.csv", index=False)
    D.to_csv(ROOT / "docs" / "data_dictionary.csv", index=False)
    print(f"repos {R.shape}, commits {len(C)}, owner commits {len(A)}, columns with nulls {(N.null_count > 0).sum()}")


if __name__ == "__main__":
    main()
