# Data Mining Final Project: Master Plan

Status: DRAFT. Topic ekhono final na. Teacher protocol approve korar age kono data collect kora jabe na.

## 1. Asole ki korte hobe

Nijeder ekta notun dataset banate hobe, ar proman korte hobe seta data mining e kaje lage. Model er accuracy main jinis na. Main jinis: data kibhabe elo, clean holo, describe holo, test holo.

Must-have:
- 1,000+ row, 8+ attribute (kompokkhe 2 nominal, 2 numeric)
- Beshirbhag data nijeder collect kora
- Classification, clustering, association ba outlier detection, jekono ekta support korbe

Je bhul gula project sesh kore dite pare:

| Bhul | Shasti |
|---|---|
| Banano / AI-generated / fake data ke collected bola | 0 mark + university case |
| Kaggle/UCI dataset abar submit | Total max 24/60 |
| Protocol approve er age data collect | Criterion B max 5/8 |
| Deviation log e na lekha | Criterion B max 5/8 |
| Late | Protidin 10%, 3 din por ar nibe na |
| Viva te nijer kaj bujhate na para | Individual mark +/-20% |

## 2. Recommended topic

**Working title:** BD-RepoPurpose: A Labelled Dataset of Public GitHub Repositories by Bangladesh-Based Developers

**Problem:** GitHub e real software, course assignment, practice project shob mishano. Researcher ba recruiter shohoje alada korte pare na konta kon type er.

**Main task:** Classification: ekta repository er purpose ki?
**Extra task (optional):** Clustering: repository der natural group ki ki?

**One row =** ekta public, non-fork repository. Protita owner theke matro 1 ta, jate ek jon er style train ar test duitatei na dhuke.

**Target label (`repo_purpose`), manush pore dibe:**
1. `ENGINEERED`: real user er jonno banano software, library ba tool
2. `LEARNING`: coursework, assignment, tutorial follow, practice
3. `SHOWCASE_OTHER`: portfolio, profile, notes, config, static demo

### Keno eta
- Public API ache, tai data legal ar repeatable
- Lokjon er kache form niye ghurte hobe na
- Protita record er source ar timestamp thake (Criterion B)
- Numeric, nominal, binary, ordinal shob type er attribute pawa jay (Criterion C)

### Existing kaj ar gap
| Existing | Ki ache | Amader difference |
|---|---|---|
| Munaiah et al. 2017 (reaper), doi 10.1007/s10664-017-9512-6 | 500 repo hate label kora, engineered vs not | General GitHub, purono, 2 class |
| PHANTOM, Pickerill et al. 2020, doi 10.1007/s10664-020-09825-8 | Commit time-series diye clustering | Notun label nai, Munaiah er ground truth use kore |
| NICHE 2023, arXiv 2303.06286 | 572 ML project, 441 engineered / 131 na | Shudhu ML project |

Gap claim (draft): Bangladesh-focused, 3-class purpose label soho dataset prathomik search e pai nai. Report e lekhar age bhalo kore literature check korte hobe.

### Planned attributes
| Type | Attributes |
|---|---|
| Numeric | size_kb, stars, forks, open_issues, commit_count, contributor_count, active_days, days_since_push, readme_words, language_count |
| Nominal | main_language, license_type, **repo_purpose (target)** |
| Binary | has_license, has_description, has_ci, has_tests, has_homepage |
| Ordinal | readme_level (none/short/medium/long), account_age_band |
| Provenance | record_id, source, collector, collected_at (model e use hobe na) |

### Sampling
- Population: public profile e location "Bangladesh" lekha GitHub user
- Feasibility check 2026-12-29: search count pray 122,000 user. Shudhu count dekha hoyeche, kono record save hoy nai. Protocol e eta likhe deya bhalo.
- Search API ek query te max 1,000 result dey, tai account-created month diye bhag kore stratified random sampling, fixed seed
- Target 1,500 repository, jate cleaning er por o 1,000 er onek upore thake
- Bias: jara location lekhe na ba "Dhaka" / "BD" lekhe tara bad porte pare; public repo chara kichu dekha jay na

### Sobcheye boro research risk: circular label
Jodi label dewa hoy "test ache, tai ENGINEERED", ar `has_tests` abar feature hoy, tahole model shudhu amader rule ta mukhosto korbe. Tai annotator label dibe README/description pore **uddeshyo** dekhe. Star, test, CI, license count dekhe label dibe na.

## 3. Bikolpo topic

| Option | Bhalo dik | Kharap dik |
|---|---|---|
| B. Local bazar price survey (item, dam, bazar, din) | Puro primary data, privacy risk kom | 1,000+ row er jonno onek bar bazar e jete hobe |
| C. Student survey (study habit, sleep, CGPA band) | Topic shohoj | 1,000 real response pawa khub kothin, consent lage, topic common |
| D. Daraz/Bikroy scraping | Data onek | Terms/permission risk; likhito permission chara na |

## 4. Kaj er dhap

Din gula group er kaj er andaj. Deadline janle thik korbo.

| Phase | Kaj | Output | Mark | Andaj |
|---|---|---|---|---|
| 0 | Topic final, protocol lekha, **teacher er sign** | docs/protocol.pdf | A, B | 2-3 din + approval |
| 1 | collect.py, annotation guide lekha; kono data na | src/, docs/ | B, E | 2 din |
| 2 | Pilot: 100-150 repo, 2 jon e label, problem thik | pilot report | B, C, E | 2-3 din |
| 3 | Full collection: 1,500 repo | data/raw, collection_log.csv | B, C | 1-2 din |
| 4 | Labelling; 20% (300) 2 jon alada kore; Cohen's kappa >= 0.60 | agreement report | E | 5-7 din |
| 5 | Quality audit, clean.py, before/after table | data/interim, processed | D | 3 din |
| 6 | EDA: five-number summary, box plot, histogram, correlation, chi-square | eda.ipynb | F | 3 din |
| 7 | 80/20 stratified split, baselines | baselines.py, result table | G | 2 din |
| 8 | Datasheet, README, licence, checksum, puro pipeline abar run | release folder | H, I | 2 din |
| 9 | Report (max 10 page), slide (15 min), viva practice | report/, slides/ | J | 4 din |

**GATE:** Phase 0 er sign chara Phase 2 shuru hobe na. Pilot o data collection, tai pilot o sign er pore.

### Baselines
Majority-class (tulona korar jonno), Decision Tree, Random Forest, Logistic Regression ba k-NN. Stratified 5-fold train set e; test set shudhu sheshe ekbar. Metric: macro-F1, ROC-AUC (one-vs-rest), confusion matrix. Scaling ar imputation shudhu train fold theke shikhbe, na hole leakage.

## 5. Privacy ar licence
- GitHub policy: public, non-personal info research e use kora jay, publication open access hote hobe. Submit er age policy abar pore nite hobe.
- Name, email, username, avatar release file e thakbe na
- Repo URL dileo manush khuje pawa jay, tai release e `record_id`; ID to URL mapping private, teacher verify korte chaile dekhabo
- Onno er README er pura text release korbo na, shudhu word count er moto feature
- GitHub token kokhono file e likhbo na

## 6. Folder

    D:\aiub\
      PLAN.md              ei file
      dm-final\
        data\raw           collect kora original, kokhono edit na
        data\interim       adha clean
        data\processed     final + train.csv, test.csv
        docs               protocol, dictionary, annotation guide, logs
        src                collect.py, clean.py, eda.ipynb, baselines.py
        ethics             permission, anonymisation note
        report             report (max 10 page)
        slides             presentation

## 7. Group er kaj bhag (4 jon dhore)
Protocol form e protita member er contribution detail e likhte bole.

| Member | Main dayitto | Labelling |
|---|---|---|
| 1 | Protocol, literature, report lead | Ha |
| 2 | collect.py, log, provenance | Ha |
| 3 | Audit, clean.py, data dictionary | Ha |
| 4 | EDA, baselines, slides | Ha |

Viva te shobai ke puro pipeline bujhate hobe, tai protita phase sheshe 15 minute nijeder moddhe explain.

## 8. Ekhon ja janar dorkar
- [ ] Topic A final, naki bikolpo?
- [ ] Group e koyjon, nam ar ID
- [ ] Final deadline ar protocol submit er date
- [ ] Teacher GitHub theke data collect allow korben kina
