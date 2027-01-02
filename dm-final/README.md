# BD-RepoRhythm (working title)

Public GitHub repositories owned by developers whose profile location mentions Bangladesh, with commit timing, prepared for a data mining course project.

**Status:** raw data collected (1,500 repositories, 31 December 2026). Cleaned and split. **Labels: version 1.0, AI-drafted; a group member reported checking them, extent not recorded, no agreement score yet.**

## Structure

    dm-final/
      README.md               this file
      requirements.txt        Python packages
      .env                    GITHUB_API token, never shared
      data/
        raw/                  never edited after collection, PRIVATE
          frame.json          user counts by account-creation date
          pilot/              150-repository pilot, 29 December
          main/
            raw_dataset.xlsx  everything in one workbook
            raw_repos.csv, raw_commits.csv, raw_owner_commits.csv
            main_repos.jsonl  original API records, source of the files above
            main_draws.jsonl  every user drawn, including those with no repository
        interim/labels/       annotator sheets
        processed/            cleaned data, train.csv, test.csv
        release/              public copy without usernames or links
      docs/                   dictionary, annotation guide, logs, reports
      src/                    collect.py, export_raw.py, clean.py, baselines.py, model_check.py, eda.ipynb, release.py,
                              collect_friends.py (optional second source, not used yet)
      tests/                  checks on the raw data
      ethics/  report/  slides/

## Run

    pip install -r requirements.txt
    python src/collect.py --batch main --target 1500 --seed-draws data/raw/pilot/pilot_draws.jsonl
    python src/export_raw.py
    python src/clean.py
    python src/baselines.py
    python src/model_check.py
    python src/release.py
    jupyter notebook src/eda.ipynb
    python -m unittest discover -s tests

`collect.py` continues from where it stopped. A new run from zero draws from live GitHub data, so counts can differ.

## Rules

- An empty cell means GitHub had no value. Raw data is never filled in. See `docs/data_dictionary.csv`.
- Raw files contain usernames and links. Do not commit, publish or share them.
- `label_source` says who made each label. AI drafts must never be reported as human labels.

## Licence

Data CC BY 4.0, code MIT. See `LICENSE`. Share `data/release/`, never `data/raw/`.
