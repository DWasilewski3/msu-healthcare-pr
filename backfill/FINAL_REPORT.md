# Backfill final report

Window: 2024-01-01 through 2026-12-13. Threshold stayed at 25 for publications. A later news pass kept verified campus headlines, press releases, and outside coverage even when the score was under 25. Year pages are under the 15 MB limit, so nothing was dropped to shrink them.

| Year | HTML size |
| --- | ---: |
| 2024 | 399 KB |
| 2025 | 731 KB |
| 2026 | 209 KB |

Kept items are the scored records in `data/items/`. Dropped counts are `dropped_low_score` from the publication pass in `backfill/progress.json`. Risk items, Henry Ford Health + MSU items, and verified news and press releases were kept even when the score was under 25.

## Totals

658 items kept. The publication pass dropped 4,007 items under the score threshold. The news pass did not add to that drop count.

| Year | Kept | Dropped under 25 | Risk | Henry Ford Health + MSU |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 196 | 1,512 | 12 | 112 |
| 2025 | 381 | 1,848 | 9 | 263 |
| 2026 | 81 | 647 | 7 | 42 |

2026 covers January through 13 December. The newest backfill day file is 2026-11-30. December 1-13 2026 produced no kept items.

### By type

| Year | Publication | Risk | News | Press release | Appointment |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024 | 129 | 12 | 48 | 7 | 0 |
| 2025 | 320 | 9 | 46 | 5 | 1 |
| 2026 | 44 | 7 | 22 | 8 | 0 |

No kept item has type grant, award, conference, or social.

### By college

| Year | Human Medicine | Osteopathic Medicine | Nursing |
| --- | ---: | ---: | ---: |
| 2024 | 161 | 31 | 4 |
| 2025 | 340 | 37 | 4 |
| 2026 | 70 | 6 | 5 |

## Top 10 scores by year

Ties at 70 are ordered by headline.

### 2024

1. 70, 2024-04-24, Human Medicine, publication. A comprehensive synthetic library of poly-N-acetyl glucosamines enabled vaccine against lethal challenges of Staphylococcus aureus.
2. 70, 2024-01-06, Human Medicine, publication. A uniform data processing pipeline enables harmonized nanoparticle protein corona analysis across proteomics core facilities.
3. 70, 2024-05-28, Human Medicine, publication. Addressing challenges in low-income and middle-income countries through novel radiotherapy research opportunities.
4. 70, 2024-01-10, Human Medicine, publication. Allele-specific control of rodent and human lncRNA KMT2E-AS1 promotes hypoxic endothelial pathology in pulmonary hypertension.
5. 70, 2024-04-25, Human Medicine, publication. Author Correction: The complex aetiology of cerebral palsy.
6. 70, 2024-01-15, Human Medicine, publication. Beyond the factor indeterminacy problem using genome-wide association data.
7. 70, 2024-02-07, Osteopathic Medicine, publication. Bile salt hydrolase acyltransferase activity expands bile acid diversity.
8. 70, 2024-03-12, Osteopathic Medicine, publication. Bullied in science: I quit my job and launched an advocacy non-profit.
9. 70, 2024-02-24, Human Medicine, publication. Creation of a point-of-care therapeutics sensor using protein engineering, electrochemical sensing and electronic integration.
10. 70, 2024-01-10, Human Medicine, publication. Deciphering maternal-fetal cross-talk in the human placenta during parturition using single-cell RNA sequencing.

### 2025

1. 78, 2025-04-25, Human Medicine, publication. Health Care Resource Utilization for Patients With Suspected Myocardial Infarction: A Secondary Analysis of the RACE-IT Randomized Clinical Trial.
2. 78, 2025-07-30, Human Medicine, publication. Pain Reprocessing Therapy vs Placebo and Usual Care for Patients With Chronic Back Pain: 5-Year Follow-Up of a Randomized Clinical Trial.
3. 78, 2025-02-07, Nursing, publication. Symptom monitoring with electronic patient-reported outcomes during cancer treatment: final results of the PRO-TECT cluster-randomized trial.
4. 70, 2025-03-10, Human Medicine, publication. A functional single-cell metabolic survey identifies Elovl1 as a target to enhance CD8+ T cell fitness in solid tumours.
5. 70, 2025-05-08, Human Medicine, publication. A retinoic acid:YAP1 signaling axis controls atrial lineage commitment.
6. 70, 2025-07-23, Osteopathic Medicine, publication. A zirconium-89-labeled antibody-drug conjugate PET probe for noninvasive monitoring of Nectin4 expression in breast cancer and lung cancer.
7. 70, 2025-05-16, Human Medicine, publication. Adaptability to climate change is difficult to predict.
8. 70, 2025-04-22, Osteopathic Medicine, publication. Aetiologies, neuroradiological features, and risk factors for mortality and long-term neurosequelae of febrile coma in Malawian children: a prospective cohort study.
9. 70, 2025-03-29, Osteopathic Medicine, publication. Application of smart responsive nanomaterials in the theranostics of gastrointestinal malignancies: Current status and future perspectives.
10. 70, 2025-04-30, Osteopathic Medicine, publication. Bacterial pathogens hijack host cell peroxisomes for replication vacuole expansion and integrity.

### 2026

1. 78, 2026-06-11, Human Medicine, publication. Remote Monitoring Approaches to Reduce Readmissions After Infection and Sepsis: A Randomized Clinical Trial.
2. 70, 2026-08-21, Human Medicine, publication. Adherence to Sedative Weaning Opportunities and Length of Stay for Critically Ill Children.
3. 70, 2026-06-24, Human Medicine, publication. Clinical Implications of Minipuberty.
4. 70, 2026-09-22, Osteopathic Medicine, publication. Decision Moments and Pulmonary Embolism Diagnostic Quality in the Emergency Department.
5. 70, 2026-06-17, Human Medicine, publication. Gestational Exposure to 10 Classes of Priority Chemicals and Birth Outcomes in the ECHO Cohort.
6. 70, 2026-09-16, Human Medicine, publication. Microbiota-derived indole limits Campylobacter jejuni colonization by inhibiting respiration and metabolism.
7. 70, 2026-06-03, Human Medicine, publication. Obexelimab for the Treatment of IgG4-Related Disease.
8. 70, 2026-02-16, Human Medicine, publication. One Health horsepower in hemostasis: SEL1Lecting stable platelet adhesion.
9. 70, 2026-09-08, Human Medicine, publication. Residential Lead Service Lines and Child Blood Lead Levels in Flint, Michigan, 2010-2019.
10. 70, 2026-04-09, Human Medicine, publication. Survival and Treatment Patterns in Stage III Inflammatory and Noninflammatory Breast Cancer.

## Source tiers

`data/source-tiers.json` has three tiers. The working list is `backfill/source-tier-list.json`, built 2026-12-14.

Scoring uses the best source on the item. Tier points are 40, 18, and 10. A tier-1 journal, national story, major honor, or new award of at least $1 million adds 25. A named dean or chair, or strong regional news, adds 12. A routine paper adds 0. A second independent outlet adds 8, and a third adds 15. Significance is 0 to 15. Every backfill item gets 5 recency points. The cap is 100.

Tier 1 includes the New England Journal of Medicine, the JAMA family, the Lancet family, Nature research journals, Science and Science Translational Medicine and Science Advances, the Cell flagships, and the named national outlets (Associated Press, Reuters, The New York Times, The Wall Street Journal, The Washington Post, NPR, BBC, CNN, STAT, KFF Health News). Tier 2 includes the Detroit Free Press, Bridge Michigan, the Lansing State Journal, MLive, The Detroit News, Crain's Detroit Business, Michigan Public, and specialty journals. Tier 3 includes MSU Today, college newsrooms, and mega-journals such as Scientific Reports and PLOS ONE.

The scorer treats Nature Communications and Cell Reports as tier 1. The written tier list says those two titles do not get the tier-1 type bonus. The code is what scored the archive.

## People outside the reference list

451 people appear on kept items and are absent from `data/researchers.json`. They are listed in `backfill/people-found-not-in-reference.json` and were not added to the reference file.

## Coverage gaps

Official social accounts were left uncovered. Collection would have required a login.

Pediatrics, Surgery, and Emergency Medicine remain thin. The reference list already records those directories as gaps, and a bare department name was not assigned to a college when Human Medicine and Osteopathic Medicine both use it.

Nursing is 4 items in 2024, 4 in 2025, and 5 in 2026. PubMed was queried for the College of Nursing. Almost all of those papers scored under 25. The news pass added the 2024 nursing items and three of the 2026 items.

Grants were queried through NIH RePORTER, NSF, and the first page of USAspending. Non-competing NIH awards under $1 million were omitted. No kept item has type grant or award. Many health-college awards could not be tied to one of the three colleges from the agency text.

OpenAlex uses institution `I87216513`, one day at a time. The free daily budget for this IP is 1,000 requests. After that, OpenAlex returned 429. These months have no OpenAlex works: 2024-07 through 2024-12, and 2025-10 through 2026-12. 2024-06 is partial (79 works, then 429 from 3 June). PubMed and Europe PMC still ran in those months. No OpenAlex API key was requested.

CourtListener returned 401 because the public search requires a token. A few months timed out instead. No court records were added.

MSU Today on the Wayback Machine failed or returned an empty CDX result on 29 months. The nursing news CDX failed or was empty on 35 months. Henry Ford Health + MSU news failed on 20 months. Human Medicine CDX failed on 17 months and Osteopathic Medicine CDX failed on 13. A second cache name was used when a saved 200 response was not CDX JSON. Live pages on humanmedicine.msu.edu hit an Incapsula wall on 19 months, and osteopathicmedicine.msu.edu did on 23 months. Those walls were not bypassed.

GDELT returned 429 on 71 queries. Wires that named Henry Ford and Michigan State without naming one of the three colleges were not filed. EurekAlert's quoted institution search is not limited to one month, so the release list was cached once and reused. A release was kept only when the opened page named Michigan State and the date fell in the window. The College of Nursing query often returned no links.

Europe PMC timed out on 13 months. bioRxiv or medRxiv timed out on 8 months. Those months kept the other sources. Publisher DOI pages sometimes returned 401 or 403. Items with a PMID were checked on PubMed. API-confirmed publications without a PMID were kept, and the bot wall was noted.

Fifty kept items have confidence low. They stayed because the item otherwise met a keep rule.

## News pass

The publication months were not rebuilt. A news-only pass appended stories to the existing day files and left every existing id in place. Campus and press-release URLs were opened without the old 45-page cap. Outside pages were capped at 80 per month after sorting by outlet tier. A new story whose title matched an existing publication was merged onto that item instead of filed again. In this run, no title matched closely enough to merge, so the new stories are their own items.

A quote is copied into `summary` only when the opened page contains the sentence and a nearby attribution (`said`, `says`, or `according to`) with a person's name. A job title in front of the name is skipped. A last name is used only when that person's full name appears once on the same page. If either the words or the speaker is missing, the quote is left out. 59 stories include a quote: 20 in 2024, 25 in 2025, and 14 in 2026. 118 of the 136 news and press-release items scored under 25 and were kept because the page was verified.

Official college hosts supply the college when the article text does not name one: `humanmedicine.msu.edu` is Human Medicine, `osteopathicmedicine.msu.edu` is Osteopathic Medicine, and `nursing.msu.edu` is Nursing. MSU Today, Henry Ford Health + MSU, and outside outlets still need a college phrase or a single health-unit department in the page text.

## Validation and push

`python scripts/validate.py` reported `Validated 387 data files.` `python scripts/build_site.py` wrote `site/2024/index.html` (408,745 bytes), `site/2025/index.html` (748,998 bytes), and `site/2026/index.html` (213,962 bytes). The year selector lists 2026, 2025, and 2024.

Publication months were committed as `Backfill YYYY-MM`. News months were committed as `Backfill news YYYY-MM` and pushed to `origin/main`. Day files dated 2026-12-14 and 2026-12-15 belong to the daily bot and were left in place. No item id collides. `data/state.json` is set to `last_run` `2026-12-14T00:00:00-05:00`, `last_item_date` `2026-11-30`, and `cursor` `backfill-complete-2026-12-13`.

## For David to review

- The daily bot has already written 2026-12-14 and 2026-12-15. `last_item_date` is the newest backfill day, 2026-11-30. Before the next daily run, decide whether the bot should start after 2026-12-15 so it does not rewrite November and December.
- 451 names in `backfill/people-found-not-in-reference.json` are on kept items and are absent from `data/researchers.json`.
- Several score-70 papers are weak PR stories that stayed because the reference lists an author in a health college and the paper shows Michigan State. Examples include the nanoparticle protein-corona paper, the genome-wide association paper, and "Adaptability to climate change is difficult to predict."
- The author correction on cerebral palsy scored 70 because it sits in a flagship journal.
- Nature Communications and Cell Reports are tier 1 in `backfill/tools/scoring.py` and are described differently in `backfill/source-tier-list.json`.
- OpenAlex from July 2024 through December 2024, and from October 2025 through December 2026, can be rerun on later days once the free daily budget resets. One day covers roughly six months of day-by-day queries.
- GitHub secret scanning found Google API keys inside cached copies of Frontiers, Hearst, and WJR pages. Those keys belong to the publishers. They were removed from git history, later cache writes redact the same pattern, and the three alerts were closed as false positives. GitHub can keep the old commit ids reachable until it garbage-collects the repository.
