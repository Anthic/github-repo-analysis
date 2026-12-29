# Commit time dekhe developer er health bola jay kina

Research date: 2026-12-29. Project: Data Mining final.

## Uttor
**Na.** GitHub commit time theke ekjon manush er health report ba "health issue er chance X%" ber kora jay na.
**Ha.** Kaj er rhythm (raat, weekend, niyomito kina) mapa jay, ar seta amader repository dataset e notun column hishebe jog kora jay.

## 1. Health keno bola jay na

| Proman | Ki peyeche | Shimaboddhota |
|---|---|---|
| Kuutila et al., arXiv 2104.13713 | 8 developer. Shobai ke eksathe dhorle repo data stress/ghum er matro 1-2% variance bojhay | Chhoto group, ek company; commit er ghonta alada kore test kora hoy nai |
| Claes et al., ICSE 2018, arXiv 1802.05084 | 86 open source project; pray dui-tritiyangsho developer 10:00-18:00 office time follow kore | Health mapa hoy nai. Lekhok ra bolen protita manush er nijer baseline lagbe |
| BurnRiSc, arXiv 2609.19422 (preprint) | Burnout er 10 case er 6 ta dhoreche | Tulonar 46 joner 11 jon ke bhul kore flag koreche; clinical confirmation nai |
| Chronotype meta-analysis, PMC8803479 | Evening type e depression OR 1.86, diabetes OR 1.30 | Group er association; ekjon er shombhabona na, karon o proman kore na |

Mul karon:
1. Commit time e ghum er duration nai. Raat 2 tay commit kore keu 8 ghonta ghumate pare.
2. Late commit ar niyomito night shift ek jinis na.
3. Ulta o hote pare: oshustho ba ghum na ashar karone manush raat jage.
4. Late-night percent diye "risk" label banano, tarpor late-night percent diyei predict kora mane circular. Model kichu shekhe na.

Late-night commit ke ghum, stress ba clinical result er sathe validate kora kono study amra pai nai. Khoja simito chilo, tai "nai" na bole "pai nai" likhte hobe.

## 2. GitHub time data koto ta thik
- REST API time dey UTC te. Bangladesh e thaka manush er jonno +6 ghonta jog korte hobe.
- Git er bhitor original offset thake, clone kore `git log` e dekha jay.
- Author date use korbo, committer date na. Local test e rebase/amend committer date bodle diyeche, author date rekheche.
- Ulta-palta date kom: 23.2M Java commit e 0.02% shondehojonok purono, 0.11% order er baire (Flint et al. 2021, arXiv 2103.11339). Kintu "dekhte thik, ashole bhul" ghonta dhora jay na.
- Bot, squash, ar bari bodlano (bidesh e thaka) manush noise anbe. Profile location purono hote pare.

## 3. Design tulona

| Design | 1,000 row | Shomossha | Shiddhanto |
|---|---|---|---|
| A. Shudhu rhythm | Shombhob | Label ar feature eki jinis theke ashe | Na |
| B. Health survey + nijer GitHub | Khub kothin | 1,000 volunteer, consent, health data | Main topic hishebe na |
| **C. Repo purpose + rhythm** | Shombhob, pilot e check | Hate label kora lage | **Recommended** |
| D. Raat er commit e bug beshi kina | Shohoj | Eyolfson et al. age i koreche | Backup |

## 4. Recommended project
**Working title:** Purpose and Work Rhythm of Public GitHub Repositories by Bangladesh-Based Developers

**Main proshno:**
1. Learning project e ki real software er cheye raat er kaj beshi?
2. Rhythm column jog korle model purpose ta aro bhalo dhorte pare kina?

**Notun column:**

| Column | Mane |
|---|---|
| night_commit_share | 00:00-04:00 (Bangladesh time) er commit er percent |
| weekend_commit_share | Shukro-Shoni bar er commit er percent |
| office_hour_share | 10:00-18:00 er commit er percent |
| median_commit_gap_hours | Dui commit er majher shadharon biroti |
| longest_gap_days | Shobcheye lomba biroti |
| main_time_block | morning / day / evening / night (nominal) |
| rhythm_reliable | Commit jothesto kina (yes/no) |

**Niyom:**
- Label dibe manush, README pore. Label korar shomoy rhythm column lukano thakbe.
- Ek owner theke ekta repo.
- Model duibar: rhythm chara, tarpor rhythm soho. Parthokko tai result. Unnoti na holeo seta valid result.
- Report e health niye kono claim na; shudhu "work rhythm".

**Sobcheye boro risk:** learning repo te onek shomoy 3-5 ta commit thake. 3 ta commit theke "raat er percent" er kono mane nai. Tai pilot e dekhbo koto repo te kompokkhe 20 ta commit ache (20 amader prosthabito shima, kono paper er na). Kom hole rhythm analysis shudhu oi subset e hobe, purpose classification puro dataset e.

## 5. Privacy
- GitHub policy researcher der public, non-personal information use korte dey, publication open access hole. Health niye alada kore kichu lekha pai nai, tai "GitHub ban koreche" lekha jabe na.
- Naam dhore health score dewa amader mote ei shimar baire, ar bhul hole manush er khoti hote pare.
- Bangladesh er Personal Data Protection Act 2026 er kotha secondary source e peyechi, mul ain pori nai. Teacher ke jiggesh kora bhalo.
- Exact commit timestamp release korbo na, shudhu percent. Timestamp diye repo khuje ber kora shohoj.

## 6. Report e cite korar age
- Number gula mul PDF e miliye nite hobe; kichu page summary tool diye pora hoyeche.
- BurnRiSc preprint, peer-reviewed bole lekha jabe na.
- "Amra prothom" lekha jabe na. Lekho: "amader khoja te emon dataset pai nai".
- Bangladesh er Shukro-Shoni weekend er jonno ekta official source lagbe.

## Sources
- https://arxiv.org/abs/2104.13713
- https://arxiv.org/abs/1802.05084
- https://arxiv.org/abs/2609.19422
- https://pmc.ncbi.nlm.nih.gov/articles/PMC8803479/
- https://arxiv.org/abs/2103.11339
- https://www.cs.purdue.edu/homes/lintan/publications/commitTime-emse14.pdf
- https://git-scm.com/docs/git-log
- https://docs.github.com/en/enterprise-server@3.23/rest/using-the-rest-api/timezones-and-the-rest-api
- https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies
- https://bdadvocacy.com/legal-updates/personal-data-protection-act-2026-in-force/
