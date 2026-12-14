# MSU Healthcare PR archive

This repository stores a daily record of public relations items for three Michigan State University healthcare colleges: Human Medicine, Osteopathic Medicine, and Nursing. An automated bot commits JSON under `data/`. GitHub Actions checks that JSON and publishes a searchable annual archive to GitHub Pages. The bot does not build the site, and the site is not committed.

The pages ask search engines not to index them. That is a `noindex` tag, not a lock. Anyone with the address can open the site, and a GitHub Pages site stays on the public internet even when the repository is private.

## Folder layout

```
.github/workflows/          validate, publish, year rollover, bot health check
data/items/YYYY/            one JSON file per day, plus .gitkeep so an empty year is kept
data/roster.json            current people
data/roster-changes.json    hires and departures
data/researchers.json       reference list of people, units and categories (not validated, not read by the site)
data/source-tiers.json      optional labels for source tiers 1–3
data/state.json             bot bookkeeping, not shown on the site
schemas/item.schema.json    daily file
schemas/roster.schema.json  roster, plus roster changes, source tiers, and bot state
scripts/validate.py
scripts/build_site.py
BACKFILL_PROMPT.md          instructions for backfilling 2024-01-01 to 2026-12-13
site-templates/             HTML, CSS, and JavaScript the build copies into the site
site/                       generated output, gitignored, rebuilt by Actions
```

## How the bot writes data

Commit only files under `data/`. Do not commit `site/`, and do not edit `scripts/`, `schemas/`, `site-templates/`, or workflows. Push to `main`. A push that touches `data/**` runs validation and, on `main`, publishes the site.

Schemas reject extra properties. `python scripts/validate.py` is the same check Actions runs. If it fails, the Pages workflow does not deploy.

### Daily items

Write one file per day:

```
data/items/YYYY/YYYY-MM-DD.json
```

The `date` field, the file name, and the year folder must all agree. `2026-02-31` is rejected. Item ids must be unique across published day files. Do not reuse an id for a different story.

Each file is an object with `date` and `items`. Each item has:

| Field | Values |
| --- | --- |
| `id` | Stable string, unique among published day files |
| `college` | `Human Medicine`, `Osteopathic Medicine`, or `Nursing` |
| `department` | Non-empty string |
| `people` | Array of names. Use `[]` when no person is named |
| `type` | `publication`, `news`, `grant`, `award`, `press-release`, `social`, `conference`, `appointment`, or `risk` |
| `headline`, `summary`, `score_reason` | Non-empty strings |
| `sources` | One or more `{ "name", "url", "tier" }`. `url` must start with `https://`. `tier` is an integer 1, 2, or 3 |
| `score` | Integer 0–100 |
| `flag` | `none` or `risk` |
| `confidence` | `high`, `medium`, or `low` |
| `categories` | Optional array. The only allowed value is `Henry Ford Health + MSU`, for any item about Henry Ford Health and MSU collaboration. Leave the field out when none applies |

When an item has more than one source, put them all on that item. The site labels that list **Merged sources**.

Items in the `Henry Ford Health + MSU` category show a **Category** line on the page, appear under the **Category** filter, and are included in the CSV as a `categories` column. Older files without `categories` stay valid.

An item needs attention when `flag` is `risk` or `type` is `risk`. The summary bar, the Needs attention section, and the Risk only filter all use that rule.

A file named `YYYY-MM-DD.sample.json` is validated and then left out of the site.

### Researchers reference file

`data/researchers.json` is a richer, read-only reference for the bot and for anyone matching news to people. It is **not** validated by `scripts/validate.py` (the script only checks the four required data files and `data/items/`) and the site build does not read it. Top-level keys:

- `meta`: build date, sources, counts, and the rules the list follows (public information only, students only with a named research role, the Natural Science rule, and the Henry Ford Health rule).
- `categories`: the three colleges, every department and unit name used, the item types, flags, confidence values, source tiers, and the special `Henry Ford Health + MSU` category with its definition and attribution rule.
- `units`: departments, divisions, centers and institutes with `url`, `news_url` and `news_url_check` (how the news link was verified).
- `people`: name, credentials, title, college, primary department, other affiliations, role category, campus, publicly listed MSU email, ORCID (empty), profile URL, research keywords, status (`active` or `unverified`), source URL, and `henry_ford`.

`henry_ford` is `null`, `"msu-employee"` or `"hfh-employee"`. People marked `hfh-employee` work for Henry Ford Health, not MSU. They are kept for reference with an `attribution_rule`: credit them in an item only when the work directly involves MSU (an MSU co-author or affiliation, a joint grant, or a joint program). College of Natural Science people appear only when tied to Human Medicine, Osteopathic Medicine or Nursing.

`data/roster.json` remains the schema-checked snapshot; `researchers.json` carries the extra fields.

### Roster, tiers, and bot state

`data/roster.json` is the current snapshot:

```json
{
  "as_of": null,
  "people": []
}
```

A person has `name`, `college`, `department`, and `title`. `status` is optional: `active` or `departed`. `as_of` is `YYYY-MM-DD` or `null`.

`data/roster-changes.json` is the hire and departure log. The site counts and lists changes whose date falls in that archive year. A change has `date`, `name`, `college`, `department`, `change` (`hire` or `departure`), and `title`. `note` is optional. The year of `date` must already have a `data/items/YYYY/` directory, or validation fails and the change would never appear.

`data/source-tiers.json` may stay `{ "tiers": [] }`. The site then uses built-in labels: tier 1 primary (college, university, or peer-reviewed), tier 2 secondary (established news or a professional organization), tier 3 tertiary (social, aggregator, or unverified). To replace those labels, add objects `{ "tier": 1, "name": "...", "description": "..." }` and keep tier numbers unique.

`data/state.json` is only for the bot:

```json
{
  "last_run": null,
  "last_item_date": null,
  "cursor": null
}
```

`last_run` is an ISO-8601 timestamp or `null`. `last_item_date` is `YYYY-MM-DD` or `null`. `cursor` is an opaque resume marker or `null`. The site does not display this file.

## What the site contains

`scripts/build_site.py` reads every published day file and writes `site/`. `site/index.html` is the current UTC year (or the latest year folder if that year does not exist yet). Each year also has `site/YYYY/index.html`, with the year’s items and roster changes embedded in the page, plus `site/data/YYYY.json`.

The year selector is the list of `data/items/YYYY/` directories. Creating a directory is what adds a year. You do not edit a separate menu.

On the page:

- Header with the title, **Updated {date}**, and links to each year. The date is the latest item or roster change in that year. An empty year shows the build date.
- Summary of total items, items by college, items that need attention, and new hires and departures.
- Filters with no external libraries: college, department, type, risk only, minimum score, date range, and text search across person, headline, summary, department, and source name.
- Top stories of the year (highest scores, up to eight, skipping a score of zero), the needs-attention log, a January-through-December timeline grouped by day, and the roster-changes log.
- Each item shows headline, summary, people, department, college, type, score, score reason, confidence, and source links. Multiple sources are labeled Merged sources.
- **Download JSON** is the full year, including roster changes. **Download CSV** and **Print / Save as PDF** use the items currently shown. Clear filters before printing the full year. The print stylesheet drops the filter controls, shows source URLs, and starts each month on a new page.

A closed year (any year before the current UTC year) is marked “Closed year” on its page. The January job rebuilds that page from the final JSON.

## Search indexing

Every generated page gets its robots meta tag from one assignment at the top of `scripts/build_site.py`:

```python
ROBOTS = "noindex, nofollow"
```

Leave that value in place while the client does not want the archive in search. When it should be listed, change that line to `index, follow` and let Actions publish again (or run **Publish archive site** by hand). The footer sentence follows the same value. Changing the tag does not hide the URL.

## Publish

| Workflow | When it runs | What it does |
| --- | --- | --- |
| `validate.yml` | Every push and pull request | Python 3.12, `scripts/validate.py` |
| `pages.yml` | Push to `main` that touches `data/**`, `scripts/**`, or `site-templates/**`, and **Run workflow** | Validate, build `site/`, upload that folder, deploy to Pages |
| `year-rollover.yml` | January 1 at 05:05 UTC, and **Run workflow** | Create `data/items/{year}/`, commit as `github-actions[bot]`, rebuild every year page, deploy. A push from Actions does not start `pages.yml`, so this workflow deploys itself |
| `health-check.yml` | Daily at 14:00 UTC, and **Run workflow** | If no commit has touched `data/items` in 36 hours, open an issue titled **Bot has not committed data**. An open issue with that title blocks a duplicate |

Workflows use `GITHUB_TOKEN`. They do not read a personal access token. Third-party and GitHub actions are pinned to a major version (`@v4`, `@v5`, and so on).

The site address will be `https://dwasilewski3.github.io/msu-healthcare-pr/`.

Deploys in `pages.yml` share a concurrency group so one publish finishes before the next starts. The January job has its own queue and deploys the closed year even when nothing new was committed, as long as the year folder is already on `main`.

If `main` requires a pull request, the January commit will fail until the ruleset lets `github-actions[bot]` push.

You can require the **Validate data** check before merging. The Pages workflow also refuses to deploy when validation fails, but a bad commit can still land on `main` until that check is required.

## Build locally

From the repo root:

```powershell
python -m pip install -r requirements.txt
python scripts/validate.py
python scripts/build_site.py
python -m http.server 8000 --directory site
```

Open `http://127.0.0.1:8000/` for the current year and `http://127.0.0.1:8000/2026/` for the year page. `site/` is gitignored. Actions builds a fresh copy on the runner.

## Settings you do once

Do these on GitHub after this repository is pushed. None of them belong in a file here.

### 1. Pages source: GitHub Actions

1. Open the repository and click **Settings**.
2. In the left sidebar, under **Code and automation**, click **Pages**.
3. Under **Build and deployment**, open **Source** and choose **GitHub Actions**.
4. Stop there. Do not pick a branch, and do not use one of the suggested starter workflows. This repo already has `.github/workflows/pages.yml`. The choice is saved when you select it; there is no separate Save button.
5. If the first **Publish archive site** run failed because Pages was still off, open **Actions**, select **Publish archive site**, and click **Run workflow**.

The address appears on the Pages settings screen after a deploy succeeds. If the deploy job sits waiting, open that run and approve the `github-pages` environment.

### 2. Bot account: collaborator with write

1. Open **Settings**.
2. Under **Access**, click **Collaborators**.
3. Click **Add people**.
4. Enter the bot account’s GitHub username and add it.
5. If GitHub asks for a role, choose **Write**. On a personal repository, **Add people** grants write when it does not show a role list. Do not choose Admin.
6. Sign in as the bot account and accept the invitation from the email or from https://github.com/notifications.

If `main` is protected, also allow that account to push, or let it open pull requests that the **Validate data** check must pass.

### 3. Fine-grained token: this repo only, Contents read and write

Create this token while signed in as **DWasilewski3**, the owner of the repository.

GitHub still does not let a fine-grained token write to a repository where the token’s user is only a collaborator. That gap is open on GitHub’s public roadmap. A token created by the bot account cannot target `DWasilewski3/msu-healthcare-pr`. The token that matches the permission below has to be created by the owner, then stored where the bot runs. Pushes made with it are attributed to DWasilewski3. The collaborator invite is still what lets the bot account itself push, if you later give that account its own credential.

A classic personal access token with the `repo` scope can authenticate as the bot account, and it cannot be limited to this one repository. Do not create one unless you accept that.

Clicks, signed in as DWasilewski3:

1. Click your profile picture, then **Settings**.
2. In the left sidebar, click **Developer settings**.
3. Under **Personal access tokens**, click **Fine-grained tokens**.
4. Click **Generate new token**.
5. Token name: `msu-healthcare-pr data bot`. Set an expiration you will actually rotate. Description: `Writes daily JSON under data/ only.`
6. Resource owner: **DWasilewski3**.
7. Repository access: **Only select repositories**. Then select **msu-healthcare-pr**. Do not choose All repositories.
8. Open **Repository permissions**. Set **Contents** to **Read and write**.
9. Leave every other repository permission at **No access**. **Metadata** stays **Read-only**. GitHub requires that and adds it for you. Do not grant Administration, Workflows, Secrets, Pull requests, or any account permission.
10. Click **Generate token**.

Copy the token once into the bot’s own secret store. Do not commit it, do not paste it into a workflow, and do not add it as an Actions secret. These workflows never read it. Do not put it in a git remote URL; that URL is easy to save into `.git/config`.

The direct form is https://github.com/settings/personal-access-tokens/new. Set the repository and the Contents permission on that form even if you open the link. The link does not limit the token to one repository by itself.
