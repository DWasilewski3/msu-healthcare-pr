# January 2024 pilot

The keep threshold stays at 25. A routine specialty paper with one source scores 23 (tier 2 = 18, type = 0, recency = 5) and is dropped. A tier-1 journal paper scores 70. Scientific Reports, PLOS ONE, and Frontiers score 15. That split is what the scoring rule was meant to do, so the threshold was not raised.

## Time and size

The first uncached pass took about 15 minutes. A later pass, reading the cache, took about 3 minutes. OpenAlex cannot take a month-long date filter together with the institution filter (the institution filter is ignored), and cursor paging now requires an API key, so Michigan State is queried one day at a time. The verified institution id is `I87216513`.

| Measure | Value |
| --- | --- |
| Day files | 17 |
| Items kept | 38 |
| Day-file JSON | 36 KB |
| `site/2024/index.html` | 96 KB |
| Cached responses for the month | about 93 MB |

## Candidates by source

| Source | Records |
| --- | --- |
| PubMed (Michigan State affiliation, plus college, Henry Ford, and risk queries) | 1,384 articles parsed. Affiliation query 832 PMIDs; Human Medicine 136; Osteopathic Medicine 690 before the Michigan State limiter was added for later months; Nursing 25; Henry Ford and Michigan State 44; risk publication types 4 |
| OpenAlex | 1,586 works |
| Europe PMC | 352 |
| NIH RePORTER | 2 after dropping non-competing continuations under $1 million |
| bioRxiv and medRxiv | 11 with a Michigan State author or institution |
| Crossref retraction/correction search | 1 |
| NSF | 25 |
| USAspending | 100 (first page of all MSU federal awards, then filtered) |
| GDELT | 51, after some queries returned 429 on the first attempt |
| Wayback candidate URLs | 53 |
| News pages opened and confirmed | 18 of 45 attempted; 59 further URLs were not opened because of the monthly cap |
| CourtListener | HTTP 401, no token |

Kept 38. Dropped below 25: 361. Out of scope (no health-college affiliation that met the match rules): 1,491.

## What was kept

| | |
| --- | --- |
| Publications | 33 |
| Risk (corrections) | 5 |
| Human Medicine | 33 |
| Osteopathic Medicine | 5 |
| Nursing | 0 |
| Henry Ford Health + MSU | 24, including routine papers kept only because of that category |
| People on kept items who are not in `data/researchers.json` | 23, listed in `backfill/people-found-not-in-reference.json` |
| Score range | 15 to 70 |

Highest scores are tier-1 papers, including Terrie Taylor in Nature Medicine and The Lancet Global Health, Roberto Romero and Jianrong Wang in Science Translational Medicine, and a JAMA Internal Medicine piece on opioid-use-disorder treatment in pregnancy.

Nursing had 25 PubMed hits. None reached 25 points. January NIH notices were almost all non-competing continuations under $1 million, which the brief says not to post. The one new award in the set (about $805,000, microbiology) could not be tied to one of the three colleges from the department or the principal investigators. No grant items were written.

News did not produce a kept item. MSU Today’s Wayback query returned 504. The College of Osteopathic Medicine site returned an Incapsula wall, so those article pages could not be read. CourtListener requires a token. Social accounts were not opened; public search without a login does not give dated official posts. GDELT pages that could be read were mostly wires that mentioned Henry Ford and Michigan State without naming one of the three colleges, so they were not filed.

`scripts/validate.py` and `scripts/build_site.py` both succeeded after this month.
