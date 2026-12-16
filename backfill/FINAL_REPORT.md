# Backfill final report

Window: 2024-01-01 through 2026-12-13. Threshold stayed at 25 for publications. A later news pass kept verified campus headlines, press releases, and outside coverage even when the score was under 25. A 16 December 2026 pass opened web-search results and appended 2026 OpenAlex papers at the same floor. Year pages are under the 15 MB limit, so nothing was dropped to shrink them.

| Year | HTML size |
| --- | ---: |
| 2024 | 458 KB |
| 2025 | 825 KB |
| 2026 | 1,037 KB |

Kept items are the scored records in `data/items/`. Dropped counts are `dropped_low_score` from the publication pass in `backfill/progress.json`. Risk items, Henry Ford Health + MSU items, and verified news and press releases were kept even when the score was under 25.

## Totals

1,176 items kept. Publication scoring dropped 6,236 items under the score threshold. Of those, 2,229 are 2026 OpenAlex papers under the floor. The news pass did not add to that drop count.

| Year | Kept | Dropped under 25 | Risk | Henry Ford Health + MSU |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 223 | 1,512 | 12 | 114 |
| 2025 | 423 | 1,848 | 9 | 276 |
| 2026 | 530 | 2,876 | 11 | 394 |

2026 covers January through 13 December. The newest backfill day file is 2026-11-30. December 1-13 2026 produced no kept items. OpenAlex stopped on 1 December 2026 with status 429, before any December day was read.

### By type

| Year | Publication | Risk | News | Press release | Appointment |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024 | 129 | 12 | 49 | 33 | 0 |
| 2025 | 320 | 9 | 47 | 43 | 4 |
| 2026 | 471 | 11 | 22 | 25 | 1 |

No kept item has type grant, award, conference, or social.

### By college

| Year | Human Medicine | Osteopathic Medicine | Nursing |
| --- | ---: | ---: | ---: |
| 2024 | 173 | 41 | 9 |
| 2025 | 367 | 42 | 14 |
| 2026 | 468 | 41 | 21 |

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

1. 78, 2026-03-23, Osteopathic Medicine, publication. Effects of Exercise and Intensive Vascular Risk Reduction on Cognitive Function in Older Adults: A Randomized Clinical Trial.
2. 78, 2026-10-30, Human Medicine, publication. Performance of 0/1 h versus 0/3 h pathways in patients with suspected myocardial infarction: a systematic review and individual participant data meta-analysis of randomised controlled trials.
3. 78, 2026-06-11, Human Medicine, publication. Remote Monitoring Approaches to Reduce Readmissions After Infection and Sepsis: A Randomized Clinical Trial.
4. 78, 2026-02-20, Osteopathic Medicine, publication. The 201 Trial: a placebo-controlled randomized phase 2 study of safety and tolerance of the c-Abl kinase inhibitor risvodetinib in untreated Parkinson’s disease.
5. 70, 2026-01-09, Human Medicine, publication. 3D organotypic skin models recapitulate autoantibody-driven pemphigus pathomechanisms and targeted therapeutic response.
6. 70, 2026-07-27, Human Medicine, publication. A Call to Center the Individual in Cardiovascular Prevention—Different Systems, Similar Outcomes.
7. 70, 2026-09-28, Osteopathic Medicine, publication. A SUPER Way to Avoid the Lost Decades of Care After Anterior Cruciate Ligament Reconstruction.
8. 70, 2026-06-23, Human Medicine, publication. A dynamic RNA hub facilitates activation-induced cytidine deaminase recruitment to the immunoglobulin heavy-chain locus.
9. 70, 2026-06-01, Human Medicine, publication. A human model of progressive pancreatic neoplasia and cancer.
10. 70, 2026-09-24, Human Medicine, publication. A knockin Ntsr1Flp driver enables intersectional and systemic targeting of heterogeneous midbrain dopamine circuits.

## Source tiers

`data/source-tiers.json` has three tiers. The working list is `backfill/source-tier-list.json`, built 2026-12-14.

Scoring uses the best source on the item. Tier points are 40, 18, and 10. A tier-1 journal, national story, major honor, or new award of at least $1 million adds 25. A named dean or chair, or strong regional news, adds 12. A routine paper adds 0. A second independent outlet adds 8, and a third adds 15. Significance is 0 to 15. Every backfill item gets 5 recency points. The cap is 100.

Tier 1 includes the New England Journal of Medicine, the JAMA family, the Lancet family, Nature research journals, Science and Science Translational Medicine and Science Advances, the Cell flagships, and the named national outlets (Associated Press, Reuters, The New York Times, The Wall Street Journal, The Washington Post, NPR, BBC, CNN, STAT, KFF Health News). Tier 2 includes the Detroit Free Press, Bridge Michigan, the Lansing State Journal, MLive, The Detroit News, Crain's Detroit Business, Michigan Public, and specialty journals. Tier 3 includes MSU Today, college newsrooms, and mega-journals such as Scientific Reports and PLOS ONE.

The scorer treats Nature Communications and Cell Reports as tier 1. The written tier list says those two titles do not get the tier-1 type bonus. The code is what scored the archive.

## People outside the reference list

931 people appear on kept items and are absent from `data/researchers.json`. They are listed in `backfill/people-found-not-in-reference.json` and were not added to the reference file.

## Coverage gaps

Official social accounts were left uncovered. Collection would have required a login.

Pediatrics, Surgery, and Emergency Medicine remain thin. The reference list already records those directories as gaps, and a bare department name was not assigned to a college when Human Medicine and Osteopathic Medicine both use it.

Nursing is 9 items in 2024, 14 in 2025, and 21 in 2026. PubMed was queried for the College of Nursing. Almost all of those papers scored under 25. The news pass added the 2024 nursing items. The web search added the interim-dean notes, the research-funding ranking, and the U.S. News climb. The OpenAlex refill added the rest of the 2026 nursing papers. The 2025 search added the 75-year history, the nurse-anesthesiology reaccreditation, and the Research Foundation professor note.

Grants were queried through NIH RePORTER, NSF, and the first page of USAspending. Non-competing NIH awards under $1 million were omitted. No kept item has type grant or award. Many health-college awards could not be tied to one of the three colleges from the agency text.

OpenAlex uses institution `I87216513`, one day at a time. The free daily budget for this IP is 1,000 requests. After that, OpenAlex returned 429. These months have no OpenAlex works: 2024-07 through 2024-12, and 2025-10 through 2025-12. 2024-06 is partial (79 works, then 429 from 3 June). 2026-01 through 2026-11 were read on 16 December 2026. The first request for 2026-12-01 returned 429, so 1-13 December 2026 still has no OpenAlex works. A later probe for the 2024 and 2025 gaps stopped again at 2024-06-03 with status 429, before July 2024 or October 2025 was requested. PubMed and Europe PMC still ran in the earlier empty months. No OpenAlex API key was requested.

CourtListener returned 401 because the public search requires a token. A few months timed out instead. No court records were added.

MSU Today on the Wayback Machine failed or returned an empty CDX result on 29 months. The nursing news CDX failed or was empty on 35 months. Henry Ford Health + MSU news failed on 20 months. Human Medicine CDX failed on 17 months and Osteopathic Medicine CDX failed on 13. A second cache name was used when a saved 200 response was not CDX JSON. Live pages on humanmedicine.msu.edu hit an Incapsula wall on 19 months, and osteopathicmedicine.msu.edu did on 23 months. Those walls were not bypassed.

GDELT returned 429 on 71 queries. Wires that named Henry Ford and Michigan State without naming one of the three colleges were not filed. EurekAlert's quoted institution search is not limited to one month, so the release list was cached once and reused. A release was kept only when the opened page named Michigan State and the date fell in the window. The College of Nursing query often returned no links.

Europe PMC timed out on 13 months. bioRxiv or medRxiv timed out on 8 months. Those months kept the other sources. Publisher DOI pages sometimes returned 401 or 403. Items with a PMID were checked on PubMed. API-confirmed publications without a PMID were kept, and the bot wall was noted.

Fifty kept items have confidence low. They stayed because the item otherwise met a keep rule.

## News pass

The publication months were not rebuilt. A news-only pass appended stories to the existing day files and left every existing id in place. Campus and press-release URLs were opened without the old 45-page cap. Outside pages were capped at 80 per month after sorting by outlet tier. A new story whose title matched an existing publication was merged onto that item instead of filed again. In this run, no title matched closely enough to merge, so the new stories are their own items.

A quote is copied into `summary` only when the opened page contains the sentence and a nearby attribution (`said`, `says`, or `according to`) with a person's name. A job title in front of the name is skipped. A last name is used only when that person's full name appears once on the same page. If either the words or the speaker is missing, the quote is left out. 59 stories include a quote: 20 in 2024, 25 in 2025, and 14 in 2026. 118 of the 136 news and press-release items scored under 25 and were kept because the page was verified.

Official college hosts supply the college when the article text does not name one: `humanmedicine.msu.edu` is Human Medicine, `osteopathicmedicine.msu.edu` is Osteopathic Medicine, and `nursing.msu.edu` is Nursing. MSU Today, Henry Ford Health + MSU, and outside outlets still need a college phrase or a single health-unit department in the page text.

## 2026 web search and OpenAlex refill

The 2026 year page had 81 items because OpenAlex had returned 429 for every day of 2026 and the college newsrooms were blocked or empty. This pass did not rebuild earlier months and did not use `--force`. The publication floor stayed at 25.

Web search used these queries:

- "MSU College of Human Medicine" 2026
- "College of Osteopathic Medicine" "Michigan State" 2026
- "College of Nursing" "Michigan State University" 2026
- "Henry Ford" "Michigan State" medicine 2026
- msutoday.msu.edu "College of Human Medicine" 2026
- "College of Human Medicine" "Detroit Free Press" 2026
- "College of Human Medicine" OR "College of Osteopathic Medicine" MLive 2026 Michigan State
- "Michigan State" "College of Human Medicine" "Lansing State Journal" 2026
- "Michigan State" "College of Human Medicine" 2026 "Detroit News" OR "Bridge Michigan"
- "College of Human Medicine" 2026 WKAR OR "Michigan Public" OR Crain's OR STAT
- "College of Nursing" "Michigan State" 2026 appointed OR grant OR award OR dean OR ranking
- "College of Osteopathic Medicine" Michigan State 2026 dean OR match OR commencement OR grant OR appointed
- msutoday.msu.edu/news/2026 "College of Human Medicine" OR "College of Nursing" OR "Osteopathic Medicine"
- henryfordmsu.org/news 2026 Michigan State
- "Rx Kids" OR "College of Human Medicine" 2026 "Bridge Michigan" OR STAT "Michigan State"
- "College of Human Medicine" 2026 July OR August OR November OR December Michigan State
- "Magrath Community Engagement Award" MSU "College of Human Medicine" 2026
- msutoday.msu.edu/news/2026/01 OR msutoday.msu.edu/news/2026/07 OR msutoday.msu.edu/news/2026/12 "College of Human Medicine" OR "College of Nursing"

49 https URLs were listed. 2 were already archived. Each remaining page was opened. 25 of 47 confirmed. The pass added 19 stories and merged 2 duplicates into existing items. One new story is filed on 2025-12-18: Linda Weglicki recommended as interim dean of the College of Nursing. The 2026 stories include the presidential One Health update, Match Day, the Henry Ford Health match, the trustee release on unifying the two medical colleges, the College of Nursing research ranking and U.S. News climb, the interim dean's first note, the five-year Henry Ford Health + MSU partnership note, the NIH women's health award, the Magrath finalist and winner notes, and the 20 November presidential letter on that award.

Incapsula blocked healthcare.msu.edu, humanmedicine.msu.edu, osteopathicmedicine.msu.edu, and publichealth.msu.edu. Those walls were not bypassed. A page was kept only when it returned HTTP 200, named Michigan State or one of the three colleges, and had a publication date from 2024-01-01 through 2026-12-13. Detroit Free Press, MLive, Lansing State Journal, Detroit News, Bridge Michigan, Crain's Detroit, STAT, WKAR, and Michigan Public were in the queries. Hits that did not confirm were not filed. Archive.org snapshots were not used as sources. Day files 2026-12-14 and 2026-12-15 were not edited.

OpenAlex was probed again after the daily budget reset. Requests for 2026-01 through 2026-11 returned 200: 11,356 works from institution `I87216513`. After merging duplicates, 431 new items were appended. 2,229 other works scored under 25. 8,646 did not map to one of the three colleges. Henry Ford Health + MSU items and risk items stayed in under 25, which is the existing keep rule. The first request for 2026-12-01 returned 429, and the refill stopped there. No API key was requested. December 1-13 remains empty.

## 2024 web search

The same search pass was run for 2024 after the 2026 refill. OpenAlex was still rate-limited, so no new papers were appended. 38 new https URLs were opened. 30 confirmed, 26 stories were added, and 1 was merged into the existing Remembrance Conference item. The new stories include Rx Kids in Flint and Kalamazoo, the Henry Ford Health and Michigan State research-center groundbreaking, the College of Osteopathic Medicine shortage-area ranking and first physician-assistant class, the College of Nursing faculty honors and nurse-practitioner clinic, the Indigenous health pathway, and the Corewell Health alliance grant.

Incapsula hosts were not requested again. MLive, Lansing State Journal, Michigan Public, STAT, and president.msu.edu did not return a 2024 story that could be opened. Hits that did not confirm were not filed. Day files 2026-12-14 and 2026-12-15 were not edited.

## 2025 web search

The same search pass was run for 2025. OpenAlex was still rate-limited, so no new papers were appended. 64 new https URLs were opened. 57 confirmed, 42 stories were added, and 2 were merged into items already on file. One of the new stories, the College of Nursing 75th anniversary, is filed on 2024-12-31. The 2025 stories include Rx Kids in Flint and six Wayne County cities, Match Day, the early-assurance pathway, the interim Human Medicine dean recommendation, six interim department chairs, the nurse-anesthesiology reaccreditation, and the first Research Foundation professor in the College of Nursing.

Incapsula hosts were not requested again. Detroit Free Press, MLive, Detroit News, Lansing State Journal, and Bridge Michigan headlines were not collected as URLs. WKAR, STAT, and Crain's Detroit did not return a 2025 story that could be opened. Hits that did not confirm were not filed. Day files 2026-12-14 and 2026-12-15 were not edited.

## Validation and push

`python scripts/validate.py` reported `Validated 583 data files.` `python scripts/build_site.py` wrote `site/2024/index.html` (468,939 bytes), `site/2025/index.html` (844,987 bytes), and `site/2026/index.html` (1,061,492 bytes). The year selector lists 2026, 2025, and 2024. `site/2026/index.html` is under the 15 MB stop.

Publication months were committed as `Backfill YYYY-MM`. News months were committed as `Backfill news YYYY-MM` and pushed to `origin/main`. The search and OpenAlex refill is committed with this report. Day files dated 2026-12-14 and 2026-12-15 belong to the daily bot and were left in place. No item id collides. `data/state.json` is set to `last_run` `2026-12-14T00:00:00-05:00`, `last_item_date` `2026-11-30`, and `cursor` `backfill-complete-2026-12-13`. `last_item_date` was not moved, because no new backfill day after 2026-11-30 falls on or before 2026-12-13.

## For David to review

- The daily bot has already written 2026-12-14 and 2026-12-15. `last_item_date` is the newest backfill day, 2026-11-30. Before the next daily run, decide whether the bot should start after 2026-12-15 so it does not rewrite November and December.
- 931 names in `backfill/people-found-not-in-reference.json` are on kept items and are absent from `data/researchers.json`.
- Several score-70 papers are weak PR stories that stayed because the reference lists an author in a health college and the paper shows Michigan State. Examples include the nanoparticle protein-corona paper, the genome-wide association paper, and "Adaptability to climate change is difficult to predict."
- The author correction on cerebral palsy scored 70 because it sits in a flagship journal.
- Nature Communications and Cell Reports are tier 1 in `backfill/tools/scoring.py` and are described differently in `backfill/source-tier-list.json`.
- OpenAlex from July 2024 through December 2024, from October 2025 through December 2025, and from 1 December 2026 through 13 December 2026, can be rerun on a later day once the free daily budget resets. The 16 December 2026 refill filled January through November 2026 and stopped on the first December request.
- GitHub secret scanning found Google API keys inside cached copies of Frontiers, Hearst, and WJR pages. Those keys belong to the publishers. They were removed from git history, later cache writes redact the same pattern, and the three alerts were closed as false positives. GitHub can keep the old commit ids reachable until it garbage-collects the repository.
