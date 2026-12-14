# Backfill prompt: MSU Healthcare PR archive, 2024-01-01 through 2026-12-13

You are an AI coding agent (Claude Code, Codex or similar) with a clone of this repository, a shell, and web access. You have none of the history behind this project, so this document is the whole brief. Read it fully before starting. Work autonomously and report at the end. Do not ask questions unless you are truly blocked.

## 1. Goal

This repo is a public relations archive for three Michigan State University health colleges: **Human Medicine**, **Osteopathic Medicine** and **Nursing**. A daily bot already writes one JSON file per day under `data/items/YYYY/`, and GitHub Actions builds a searchable site from it. The site only has data from the day the bot started (2026-12-14).

Your job is to **backfill history from 2024-01-01 through 2026-12-13** so the site shows items over time. Research publications, news, grants, awards, press releases, official social posts, conference activity, appointments and risk (negative coverage) items, score them, and write them as daily files that match `schemas/item.schema.json`.

## 2. Hard rules

- **Public information only.** Never include private data, home addresses, personal social accounts, or anything behind a login. For students, include only publicly posted research output, awards or news.
- **Never invent anything.** Every item needs at least one working `https://` URL that you opened and confirmed supports the item. No made-up quotes, people, dates or links. If you cannot verify, leave the item out.
- **No emails.** Do not send or draft any email. The daily bot's email job is not part of this task.
- **Files you may write:** `data/items/2024/`, `data/items/2025/`, `data/items/2026/` (day files only), `data/source-tiers.json`, `data/state.json`, and a working folder `backfill/` at the repo root.
- **Files you must not edit:** anything in `.github/workflows/`, `scripts/`, `schemas/`, `site-templates/`, `data/roster.json`, `data/roster-changes.json`, `data/researchers.json`, `README.md`. If you think one of them needs a change, say so in your final report instead.
- Do not touch `data/items/2026/2026-06-15.sample.json`. Never delete or rewrite day files for dates from 2026-12-14 on.
- Never print or log any access token. If pushing needs a token, use whatever the clone is already configured with.

## 3. Read these first

1. `README.md` (folder layout, daily item format, how the site is built).
2. `schemas/item.schema.json` (the exact shape; extra properties are rejected).
3. `data/researchers.json` (the reference file described in section 5).
4. `data/items/2026/2026-06-15.sample.json` (fictional example of a valid day file; the build ignores sample files).
5. `scripts/validate.py` and `scripts/build_site.py` (what runs in CI).

## 4. Scope and who counts

COLLEGES IN SCOPE
1. College of Human Medicine (MD program)
2. College of Osteopathic Medicine (DO program, including PA Medicine and Global Health)
3. College of Nursing
Included: every active MSU faculty member, researcher, postdoc, resident/fellow, clinical or research staff member, and currently enrolled student in these colleges, plus each department, division, center, and institute as an organization. Prioritize faculty and principal investigators.
Excluded: anyone not currently at MSU (alumni who left, former employees, people who moved on). Adjunct or courtesy appointees count only if MSU currently lists them in a directory.
Use public information only. Never include private data, home addresses, or personal social accounts. For students, include only publicly posted research output, awards, or news.

### Backfill changes to those scope rules (these override the text above)

- **Historical affiliation counts.** A person counts for an item if they were at MSU in one of these three colleges **when the item was published**, even if they have since left or retired. Take the affiliation from the item itself (the publication's author affiliation line, the article text, the press release byline or boilerplate). Do not use today's roster to exclude someone. Do not require that the person still appears in `data/researchers.json`.
- **`data/researchers.json` is a starting list, not a limit.** It lists about 2,200 people active at MSU on 2026-12-14, with department, college, role and research keywords, plus every unit with its URL and news page. Use it for name lookup and department names. It misses people who left before December 2026, and its department list reflects today's names.
- **Henry Ford Health (HFH) rule.** People who work for Henry Ford Health and not MSU (marked `henry_ford: "hfh-employee"` in the reference file) are credited in an item only when the work directly involves MSU: an MSU co-author or MSU affiliation on the paper, a joint grant, or a joint Henry Ford Health + MSU program. Otherwise leave them out. People marked `msu-employee` are normal MSU people.
- **Henry Ford Health + MSU category.** Any item about Henry Ford Health and MSU collaboration (the joint Health Sciences partnership, joint research, joint programs, news about the partnership) must carry `"categories": ["Henry Ford Health + MSU"]`. It is optional for all other items: leave the field out.
- **Natural Science rule.** A College of Natural Science (or other non-health) MSU person counts only if they are tied to one of the three health colleges in some listing: for example a joint or secondary appointment in a CHM, COM or Nursing department, a listing in a college directory, or the item itself names the health college. An author with only a Natural Science affiliation does not count.
- Adjunct and courtesy appointees count when the item shows an MSU health-college affiliation.

## 5. The reference file: `data/researchers.json`

Top-level keys: `meta` (build date, rules, counts), `categories` (colleges, departments and units, item types, flags, special categories), `units` (departments, divisions, centers, institutes with `url` and `news_url`) and `people`. Each person has `name`, `credentials`, `title`, `college`, `primary_department`, `other_affiliations`, `role_category`, `campus`, `msu_email` (only if public), `profile_url`, `research_keywords`, `status` (`active` or `unverified`), `source_url` and `henry_ford` (null, `msu-employee` or `hfh-employee`).

Use it to: build name and keyword matchers, pick the right `department` string (use exactly the names in `categories.departments_and_units` when they fit; if the item names a department that is not listed, use the name from the item), and find each unit's news archive. People you find who are not in the file go in `backfill/people-found-not-in-reference.json` (name, college, department, evidence URL, date) so David can review them. Do not edit the reference file.

If an item is about a college as a whole with no department, use `College-level` as the `department`.

## 6. Matching, merging, scoring, risk and accuracy rules (from the daily bot's own prompt)

3. Find items, using three passes:
   a. Publications: search PubMed, Europe PMC, Crossref, OpenAlex, and bioRxiv/medRxiv for items in the window with MSU affiliation in the three colleges. Use NIH RePORTER and Grants.gov results for new awards.
   b. News: search news sites and wires for MSU Human Medicine, Osteopathic Medicine, Nursing, each department name, and (in batches) roster names. Check MSU Today, each college's news page, and department news pages.
   c. Other activity: press releases (EurekAlert, MSU), social media posts from official college, department, and lab accounts, conference presentations and awards, appointments, and honors.
4. Match each item to roster people and departments. Match on full name plus MSU affiliation. Never attribute an item to a person on a name match alone (name collisions are common). If unsure, mark confidence "low" and include only if the item is otherwise important.
5. De-duplicate and merge. If one story appears in many outlets, produce ONE item with one summary and a list of up to 5 sources, listing the highest-ranked source first. Treat a press release and its news coverage as one story.
6. Rank and score (see PRIORITIZATION).
7. Flag negative coverage (see RISK FLAGS).

Backfill adjustments: "roster" below means the reference file plus historical affiliations as described in section 4. Writing outputs (step 8) and email (step 9) are replaced by section 9 of this document.

PRIORITIZATION).
7. Flag negative coverage (see

RISK FLAGS).
8. Write outputs: save the day's items as data/items/YYYY/YYYY-MM-DD.json, update data/roster.json, data/roster-changes.json, and data/state.json, then commit and push to main with the message "Daily update YYYY-MM-DD". Do not edit any HTML or workflow files. GitHub Actions builds the website from your data.
9. Email the brief to dalin.clark@msu.edu (see EMAIL RULES).
10. If any step fails, retry once. If it still fails, email DAVID_EMAIL with the step and error, and still send the client brief with whatever you completed plus a one-line note that some sources were unavailable.

PRIORITIZATION
You decide which sources matter most. Rank every source on two factors: total audience (monthly readers or viewers, subscribers, circulation) and reputation (editorial standards, peer review, trust, scientific standing). Build and keep a tier list in data/source-tiers.json with a short reason for each, and refine it over time.
- Tier 1: top journals (for example NEJM, JAMA family, The Lancet family, Nature/Science/Cell families), national and international outlets (for example AP, Reuters, NYT, WSJ, Washington Post, NPR, BBC, CNN), and major health news (STAT, KFF Health News).
- Tier 2: respected specialty journals, major regional outlets (Detroit Free Press, Bridge Michigan, Lansing State Journal, MLive), national trade press.
- Tier 3: local news, university and department sites, blogs, social media, aggregators.
For journals, use impact signals (for example journal impact factor or OpenAlex 2-year mean citedness) and field standing.
Score each item 0-100: source tier (up to 40), item type (new grant of $1M or more, major award, high-impact paper, or national news mention scores higher than routine items) (up to 25), number of independent outlets (up to 15), subject significance and public interest (up to 15), and recency (up to 5). Include your one-line reason for the score.

RISK FLAGS (negative coverage)
Put these in a separate "Needs Attention" section, always at the top of the email, and mark them in the data with flag: "risk". Flag: retractions and corrections of MSU-authored papers, expressions of concern, research misconduct allegations, lawsuits, regulatory actions, patient safety incidents, accreditation problems, data breaches, labor disputes, controversial public statements by affiliated people, and strongly negative coverage or viral criticism. For each: what happened, who is involved, the source, how widely it is spreading, and whether MSU has responded. Be factual and neutral. Do not speculate about guilt. Label unverified claims as unverified.

ACCURACY RULES
- Every item needs at least one working URL. Never invent items, quotes, people, or links. If you cannot verify something, leave it out or label it "unconfirmed".
- Summaries are your own words: 1-2 sentences. Never copy long passages from articles.
- Use exact names, titles, and journal names.
- If nothing is found for a college, say so rather than padding.

### Source tiers file

`data/source-tiers.json` must stay valid against the schema: exactly `{"tiers":[{"tier":1,"name":"...","description":"..."}, ...]}` for tiers 1 to 3, with unique tier numbers and **no other properties**. Put the tier definitions and example outlets in the `description` text. Because the schema rejects extra properties, write the full outlet by outlet ranking (outlet, audience, reputation, tier, one-line reason, journal impact signal such as OpenAlex 2-year mean citedness) to `backfill/source-tier-list.json`, and apply it consistently. Build this list **before** scoring any items, then refine it as you find new outlets and journals.

## 7. Item format (must match `schemas/item.schema.json`)

```json
{
  "date": "YYYY-MM-DD",
  "items": [
    {
      "id": "YYYYMMDD-001",
      "college": "Human Medicine | Osteopathic Medicine | Nursing",
      "department": "string",
      "people": ["Full Name"],
      "type": "publication | news | grant | award | press-release | social | conference | appointment | risk",
      "headline": "string",
      "summary": "1-2 sentences, own words",
      "sources": [{"name": "string", "url": "https://...", "tier": 1}],
      "score": 0,
      "score_reason": "string",
      "flag": "none | risk",
      "confidence": "high | medium | low",
      "categories": ["Henry Ford Health + MSU"]
    }
  ]
}
```

- One file per day: `data/items/YYYY/YYYY-MM-DD.json`. The `date`, the file name and the year folder must agree. **Write a file only for days that have at least one item.** Do not write empty days.
- `id` must be unique across all published day files. Use `YYYYMMDD-001`, `YYYYMMDD-002`, and so on per day. Never reuse an id for a different story.
- The item's day is the date the story was first published (online publication date for a paper, article date for news, award or notice date for a grant, event date for a conference or appointment announcement), in America/Detroit time. For a merged story, use the earliest date.
- `college` is one of three exact strings. If an item involves more than one college, use the primary one (the first author's or lead person's college).
- `people` is an array of full names; use `[]` when no person is named. Keep it to the MSU health-college people involved (for a large paper, the first, last and corresponding authors from MSU, at most six).
- `sources`: up to 5, highest tier first, each with `name`, `url` (must start with `https://`) and `tier` 1, 2 or 3.
- `score` is an integer 0 to 100; `score_reason` is one line. `flag` is `risk` for negative coverage items (also set `type` to `risk` for those).
- `categories` is optional and the only allowed value is `Henry Ford Health + MSU`.
- The schema rejects extra properties.

## 8. Where to look: methods per source

Build small, re-runnable scripts under `backfill/tools/` that pull candidate records into `backfill/candidates/YYYY-MM/`, normalize them, and only then turn them into items. Cache every response so a re-run does not hit the source again. Use your own judgment for matching and summaries; use scripts for fetching and bulk filtering.

### 8.1 Publications

- **PubMed E-utilities** (`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/`, `esearch` then `efetch` XML, use `usehistory=y` and page with `retstart`). Query per college and per month using the publication date field, for example:
  `("Michigan State University"[Affiliation]) AND ("College of Human Medicine"[Affiliation] OR "Human Medicine"[Affiliation]) AND ("2024/01/01"[dp] : "2024/01/31"[dp])`
  Repeat with `"College of Osteopathic Medicine"`, `"Osteopathic Medicine"`, `"College of Nursing"`, and with each department name from the reference file (for example `"Department of Pediatrics and Human Development"`). Also run `"Michigan State University"[Affiliation]` alone and classify by the affiliation strings. Also search `"Henry Ford"[Affiliation] AND "Michigan State"[Affiliation]` for the Henry Ford Health + MSU category. Parse every author's affiliation string from the XML. Check `Retracted Publication`, `Retraction of Publication`, `Expression of Concern` and `Published Erratum` publication types for risk items.
- **OpenAlex** (`https://api.openalex.org/works`, cursor paging, add `mailto=`). Find the MSU institution id first (`/institutions?search=Michigan State University`; it is commonly `I87216513`, but verify). Filter, for example: `authorships.institutions.lineage:<MSU id>,from_publication_date:2024-01-01,to_publication_date:2024-01-31`. Use `raw_affiliation_strings` on each authorship to decide the college and department. Use `/sources` `summary_stats.2yr_mean_citedness` for the journal impact signal. Use OpenAlex author ids to avoid name collisions.
- **Europe PMC** REST (`https://www.ebi.ac.uk/europepmc/webservices/rest/search`), for example: `AFF:"Michigan State University" AND (AFF:"Human Medicine" OR AFF:"Osteopathic" OR AFF:"College of Nursing") AND FIRST_PDATE:[2024-01-01 TO 2024-01-31]`, with `resultType=core` and cursor paging. Good for preprints and full affiliation text.
- **Crossref** (`https://api.crossref.org/works`, add `mailto=`): DOI metadata, publication dates, and retractions or corrections (`filter=update-type:retraction` or `update-type:correction` with date filters). Affiliation data is sparse, so use it to enrich, not to discover.
- **medRxiv and bioRxiv** (`https://api.biorxiv.org/details/medrxiv/2024-01-01/2024-01-31/<cursor>` and `.../biorxiv/...`): filter on `author_corresponding_institution` and the author list for Michigan State. Treat a preprint and its later journal version as separate dated events but do not double count the same news; link the preprint as a source on the paper's item when both fall close together.

### 8.2 Grants and awards

- **NIH RePORTER v2** (POST `https://api.reporter.nih.gov/v2/projects/search`, page with `offset`/`limit` up to 500, about 1 request per second). Criteria: `org_names: ["MICHIGAN STATE UNIVERSITY"]` and an `award_notice_date` or `project_start_date` range per month. The response includes the PI names, the organization department (`dept_type` and `org_dept`), project title and award amount. Keep awards whose PI or department is in the three colleges (match against the reference file and department names like Medicine, Pediatrics and Human Development, Family Medicine, Physiology, Pharmacology and Toxicology, Nursing and so on). Treat a new award or a new competing year as the event; do not post a non-competing continuation unless it is large.
- **Grants.gov** is mainly opportunities. For awards use **USAspending.gov** (`https://api.usaspending.gov/api/v2/search/spending_by_award/`, recipient `MICHIGAN STATE UNIVERSITY`), the **NSF Award Search API**, and agency pages (CDC, HRSA, DoD CDMRP, PCORI, American Heart Association, ACS). Foundation and state grants usually surface through MSU Today and college news.
- Awards and honors: college news pages, MSU Today, society sites (for example AAAS fellows, NAM, ACS, AHA, AOA, AACN fellows), journal editor appointments.

### 8.3 News, press releases, appointments, conferences

- **MSU Today** (`https://msutoday.msu.edu`) archive and search by college and by topic.
- Each college news page and each department or center news page. The reference file has `news_url` for each unit; some are JavaScript-rendered. If a page lists too few items, use the **Wayback Machine** (`https://web.archive.org/cdx/search/cdx?url=<site>/*&from=2024&to=2026&output=json&collapse=urlkey`) to enumerate dated article URLs, then open them. Article pages carry the real publication date; use it.
- **EurekAlert** (search by institution "Michigan State University" and by college names, date-sorted), plus journal publisher press pages.
- **Press and wires:** Detroit Free Press, Bridge Michigan, Lansing State Journal, MLive, WKAR, Michigan Public, Crain's Detroit, Detroit News, Michigan Radio, STAT, KFF Health News, AP, Reuters and national outlets. Use their own site search, **GDELT DOC 2.0 API** for discovery by phrase and date window (it caps each query to a short window, so query month by month), and web search with exact phrases like "MSU College of Human Medicine". Open each hit to confirm the date and the MSU connection.
- **Henry Ford Health + MSU:** `https://henryfordmsu.org/news-and-events`, Henry Ford Health newsroom, MSU Today stories on the partnership, and the Detroit and Michigan business and health press.
- **Appointments, deans, chairs, residents, accreditation:** college news, MSU Board of Trustees agendas and minutes (`trusteesmsu.edu`), MSU Office of the Provost announcements, specialty society announcements.
- **Conferences:** a conference item is a notable presentation, keynote, society award or published abstract naming an MSU health-college person; sources are college or society pages and press releases. Skip routine poster listings without a news or society page.
- **Official social posts:** only public posts from official college, department, center and lab accounts that you can open without logging in (Facebook pages, LinkedIn pages, X, Instagram, YouTube, Bluesky). Many are not fetchable or searchable by date without login; do not use credentials, scrape private content or use unofficial workarounds. Include a social item only when you can open it and confirm its date and account. Record the gap honestly in the final report. Social items are tier 3 and usually score low unless they carry news not found elsewhere.

### 8.4 Risk items (negative coverage)

Search each month for: retractions, corrections and expressions of concern on MSU health-college papers (PubMed, Crossref, Retraction Watch Database), misconduct allegations, lawsuits (CourtListener and local court coverage), regulatory actions (FDA, HHS OCR breach portal, Michigan LARA), patient safety incidents, accreditation actions (LCME, COCA, ACGME, CCNE, ACEN), data breaches, labor disputes, controversial public statements by affiliated people, and strongly negative or viral coverage. Follow the RISK FLAGS rules above: neutral, factual, label unverified claims as unverified. Set `type: "risk"` and `flag: "risk"`.

## 9. Process

1. **Setup.** Create `backfill/`. Write `backfill/progress.json` (status per month: `pending`, `in-progress`, `done`, with counts, item totals, started and finished times, and notes on source gaps). Keep it updated and committed; it is how you resume after an interruption. `backfill/` is ignored by CI. Build `backfill/source-tier-list.json` and `data/source-tiers.json` (section 6) first.
2. **Pilot.** Do 2024-01 only, completely. Measure items per source type, time spent, and the size of the resulting JSON. Report the numbers in `backfill/pilot-report.md`, then continue (do not wait for a reply). Adjust the keep threshold (section 10) if needed.
3. **Month by month, oldest first** (2024-01 through 2026-12, the last month ending 2026-12-13). For each month:
   1. Pull candidates from every source in section 8, each cached under `backfill/candidates/YYYY-MM/`.
   2. Match to people, colleges and departments using the rules in sections 4 to 6. Name match alone is never enough; require an MSU health-college affiliation shown in the item or an unambiguous match on person plus department or keywords plus MSU.
   3. Dedupe and merge: one item per story across outlets and across API sources (match by DOI, URL, title similarity and people). Keep a running index `backfill/seen.json` (DOIs, canonical URLs, story keys) so a story is never written twice, even in different months.
   4. Score every item with the PRIORITIZATION formula and write one reason line.
   5. Write the day files for that month (`data/items/YYYY/YYYY-MM-DD.json`, only days with items, ids `YYYYMMDD-NNN`).
   6. Verify a random sample of at least 10 items per month by re-opening their URLs and confirming date, people and claim. Fix or drop failures. Verify **all** risk items.
   7. Run `python3 scripts/validate.py` (install `jsonschema` with `python3 -m pip install -r requirements.txt`, or use a venv) and `python3 scripts/build_site.py`. Both must pass. Fix and re-run until they do.
   8. Commit: `git add data backfill && git commit -m "Backfill YYYY-MM"`, then `git pull --rebase origin main` and `git push origin main`. If the clone cannot push, keep committing locally and say so in the final report.
4. Pause politely between sources and respect rate limits (section 11).

## 10. Volume, scoring and keeping the site usable

Be realistic about volume. The three colleges together produce **thousands of publications per year** (a first estimate is 1,000 to 3,000 a year; measure it in the pilot), but only dozens to a few hundred stories of other types per year. Publications will dominate unless scoring keeps them in check. The site loads a whole year as one embedded JSON blob, so size matters.

Rules:
- Collect and score everything you find at full depth. Cover every item type, including grants, awards, press releases, appointments, conferences, social and risk.
- **Keep every item scoring 25 or higher, and every risk item and every Henry Ford Health + MSU item regardless of score.** Drop routine, low scoring items (for example a mid-tier journal paper with no coverage) below 25, but count them in `backfill/progress.json` as `dropped_low_score`.
- After each year is finished, check the size of `data/items/YYYY/*.json` combined and of `site/YYYY/index.html` after `build_site.py`. If a year page exceeds roughly 15 MB, raise the threshold for that year (try 30, then 35) until it does not, and record the threshold in the progress file. Never silently truncate; keep thresholds consistent within a year.
- Scores must follow the formula consistently, with the highest tier journals and national coverage at the top. The "Top stories" view of each year depends on the score being meaningful.
- Expect this to take many hours and many requests. Work in batches, checkpoint often, and prefer API based discovery over page scraping.

## 11. Rate limits and politeness

- Send a descriptive `User-Agent` such as `MSU-HealthPR-backfill/1.0 (contact: h0ravpjf@mail.grokbot.com)`. Use that address only as the contact value API providers ask for (`mailto=` for OpenAlex and Crossref, `email=` and `tool=` for NCBI). Do not send mail to it.
- NCBI E-utilities: at most 3 requests per second without an API key, 10 with one. OpenAlex and Crossref: use the polite pool (`mailto`) and stay under about 10 per second. NIH RePORTER: about 1 per second. bioRxiv: 1 per second. Europe PMC: under 5 per second. News and university websites: 1 request per second or slower per host, and honor `robots.txt`.
- Back off exponentially on HTTP 429 and 5xx. Cache everything so nothing is fetched twice.
- Do not log in anywhere, bypass paywalls or bot checks, or use credentials that are not part of the clone. If a page needs a browser check or a login, note it as a gap and move on.

## 12. Finishing: `data/state.json`

When all months are done and validated, set `data/state.json` so the daily bot continues from 2026-12-14 without duplicating:

```json
{
  "last_run": "2026-12-14T00:00:00-05:00",
  "last_item_date": "<the newest day file date you wrote, on or before 2026-12-13>",
  "cursor": "backfill-complete-2026-12-13"
}
```

Also make sure no backfill day file is dated 2026-12-14 or later and that ids do not collide with existing ones. Leave `backfill/seen.json` committed so the daily bot (or a person) can check it for dedupe. Commit with `Backfill state` and push.

## 13. Final report

When done, write `backfill/FINAL_REPORT.md` and print it. Include: total items by year, type and college; items kept and dropped under the threshold per year; counts of `risk` and `Henry Ford Health + MSU` items; the top 10 items by score per year; the source tier list summary; number of people found who are not in `data/researchers.json` (and the file path); sources or months you could not cover or only partly covered (especially social, Pediatrics, Surgery, Emergency Medicine, and any paywalled or blocked sites) and why; any items you were unsure about and how you handled them; the final result of `validate.py` and `build_site.py`; commit and push status; and anything David should review or decide.
