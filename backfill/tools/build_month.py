"""Build one month of archive day files from cached public sources."""

from __future__ import annotations

import argparse
import html
import json
import random
import re
import sys
import traceback
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import fetchers
import http_cache
import reference_data
import scoring

ROOT = Path(__file__).resolve().parents[2]
BACKFILL = ROOT / "backfill"
DATA_ITEMS = ROOT / "data" / "items"
WINDOW_START = "2024-01-01"
WINDOW_END = "2026-12-13"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def norm_title(title: str) -> str:
    text = title.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    stop = {
        "the", "a", "an", "of", "and", "or", "in", "on", "for", "with", "to", "from",
        "msu", "michigan", "state", "university", "college", "study", "new",
    }
    tokens = [token for token in text.split() if token not in stop and len(token) > 2]
    return " ".join(tokens[:12])


def title_tokens(title: str) -> set[str]:
    return set(norm_title(title).split())


def similar(left: str, right: str) -> float:
    a = title_tokens(left)
    b = title_tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def clean(value: str) -> str:
    text = html.unescape(value or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def html_to_text(raw: bytes) -> str:
    text = raw.decode("utf-8", errors="replace")
    text = re.sub(r"(?is)<script\b.*?>.*?</script>", " ", text)
    text = re.sub(r"(?is)<style\b.*?>.*?</style>", " ", text)
    text = re.sub(r"(?is)<[^>]+>", " ", text)
    return clean(html.unescape(text))


MONTH_NAMES = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

OFFICIAL_COLLEGE_HOSTS = {
    "humanmedicine.msu.edu": "Human Medicine",
    "osteopathicmedicine.msu.edu": "Osteopathic Medicine",
    "nursing.msu.edu": "Nursing",
}

CAMPUS_HOSTS = ("msu.edu", "henryfordmsu.org", "eurekalert.org", "newswise.com")


def page_date(raw: bytes) -> str | None:
    text = raw.decode("utf-8", errors="replace")
    head = text[:8000]
    patterns = (
        r'property="article:published_time"\s+content="(\d{4}-\d{2}-\d{2})',
        r'content="(\d{4}-\d{2}-\d{2})[^"]*"\s+property="article:published_time"',
        r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})',
        r'datetime="(\d{4}-\d{2}-\d{2})',
        r'name="pubdate"\s+content="(\d{4}-\d{2}-\d{2})',
    )
    for pattern in patterns:
        match = re.search(pattern, head, flags=re.I)
        if match and fetchers.in_window(match.group(1)):
            return match.group(1)
    named = re.search(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(20\d{2})\b",
        head,
        flags=re.I,
    )
    if named:
        try:
            found = date(int(named.group(3)), MONTH_NAMES[named.group(1).lower()], int(named.group(2)))
        except ValueError:
            found = None
        if found is not None and fetchers.in_window(found.isoformat()):
            return found.isoformat()
    return None


def is_campus_source(url: str) -> bool:
    host = scoring.host_of(url)
    return host == "msu.edu" or any(host == suffix or host.endswith("." + suffix) for suffix in CAMPUS_HOSTS)


def _on_msu_site(url: str) -> bool:
    host = scoring.host_of(url)
    return host == "msu.edu" or host.endswith(".msu.edu") or host.endswith("henryfordmsu.org")


def _cache_month(url: str, month: str) -> str:
    # EurekAlert's search is not limited to one month, so keep one shared copy.
    host = scoring.host_of(url)
    if host == "eurekalert.org" or host.endswith(".eurekalert.org"):
        return "shared"
    return month


def official_college(record: dict) -> str | None:
    urls = [record.get("url") or ""]
    for stub in record.get("source_stubs") or []:
        urls.append(stub.get("url") or "")
    for url in urls:
        host = scoring.host_of(url)
        for domain, college in OFFICIAL_COLLEGE_HOSTS.items():
            if host == domain or host.endswith("." + domain):
                return college
    return None


def risk_kind(record: dict) -> str | None:
    types = " ".join(record.get("pub_types") or [])
    title = (record.get("title") or "").lower()
    if record.get("kind") == "risk":
        return record.get("risk_kind") or "correction"
    if "retract" in types or title.startswith("retraction"):
        return "retraction"
    if "expression of concern" in types or "expression of concern" in title:
        return "expression of concern"
    if "erratum" in types or "correction" in types or title.startswith("erratum") or title.startswith("correction"):
        return "correction"
    return None


CITEDNESS: dict = {}


def citedness_lookup(issn: str, journal: str) -> float | None:
    cache_path = BACKFILL / "candidates" / "shared" / "journal-citedness.json"
    if not CITEDNESS and cache_path.exists():
        CITEDNESS.update(load_json(cache_path, {}))
    key = (issn or "").strip() or scoring.normalize_journal(journal)
    if not key:
        return None
    if key in CITEDNESS:
        return CITEDNESS[key]
    value = None
    blocked = False
    if issn:
        compact = issn.replace("-", "")
        for probe in (issn, compact):
            url = f"https://api.openalex.org/sources?filter=issn:{probe}&mailto={fetchers.EMAIL}"
            status, payload = http_cache.get_json(url, "shared", f"v1-source-issn-{probe}")
            if status == 429:
                blocked = True
                break
            if status == 200 and isinstance(payload, dict):
                results = payload.get("results") or []
                if results:
                    stats = results[0].get("summary_stats") or {}
                    raw = stats.get("2yr_mean_citedness")
                    if isinstance(raw, (int, float)):
                        value = float(raw)
                        break
    if blocked:
        return None
    CITEDNESS[key] = value
    save_json(cache_path, CITEDNESS)
    return value


def discover_news(month: str, notes: list[str]) -> list[dict]:
    start, end = fetchers.month_bounds(month)
    found: list[dict] = []
    seen = set()
    patterns = [
        "msutoday.msu.edu/news/*",
        "humanmedicine.msu.edu/news/*",
        "osteopathicmedicine.msu.edu/news*",
        "nursing.msu.edu/news*",
        "henryfordmsu.org/news*",
    ]
    for index, pattern in enumerate(patterns):
        params = (
            "https://web.archive.org/cdx/search/cdx?url="
            + pattern
            + f"&from={start.strftime('%Y%m%d')}&to={end.strftime('%Y%m%d')}"
            + "&output=json&fl=original,timestamp,statuscode&filter=statuscode:200&collapse=urlkey&limit=80"
        )
        try:
            status, payload = http_cache.get_json(params, month, f"v1-wayback-{index}")
            if status != 200 or not isinstance(payload, list):
                # Timeouts are not cached. A cached 200 that is not CDX JSON is an empty or blocked body.
                status, payload = http_cache.get_json(params, month, f"v2-wayback-{index}")
        except Exception as exc:
            notes.append(f"Wayback {pattern} failed: {exc}")
            continue
        if status != 200 or not isinstance(payload, list) or len(payload) < 2:
            notes.append(f"Wayback {pattern} status {status}")
            continue
        for row in payload[1:]:
            if not isinstance(row, list) or not row:
                continue
            original = row[0]
            if not isinstance(original, str):
                continue
            if original.startswith("http://"):
                original = "https://" + original[len("http://") :]
            if not original.startswith("https://"):
                continue
            path = urlparse(original).path.lower()
            if path.endswith((".jpg", ".jpeg", ".png", ".gif", ".css", ".js", ".svg", ".xml", ".pdf", "/")):
                continue
            if path.rstrip("/").endswith(("/news", "/deans-update", "/memoriam", "/news_overview/news")):
                continue
            if re.search(r"(19\d{2}|200\d|201\d|202[0-3])", path) and not re.search(r"202[4-6]", path):
                continue
            if original in seen:
                continue
            if path.count("/") < 2:
                continue
            seen.add(original)
            found.append(
                {
                    "origin": "wayback",
                    "kind": "news",
                    "title": "",
                    "date": None,
                    "doi": "",
                    "pmid": "",
                    "journal": "",
                    "issn": "",
                    "authors": [],
                    "pub_types": [],
                    "amount": None,
                    "award_id": "",
                    "url": original,
                    "source_name": urlparse(original).netloc,
                    "needs_page": True,
                }
            )
    notes.append(f"Wayback candidate URLs {len(found)}")
    return found


def _blocked_page(body: bytes) -> bool:
    head = body[:12000].decode("utf-8", errors="replace").lower()
    return "incapsula" in head or "_incapsula_resource" in head


def confirm_pages(
    records: list[dict],
    month: str,
    notes: list[str],
    outside_cap: int = 45,
    campus_uncapped: bool = False,
) -> list[dict]:
    news = [record for record in records if record.get("needs_page")]
    others = [record for record in records if not record.get("needs_page")]
    news.sort(
        key=lambda record: (
            scoring.news_tier(record.get("url") or ""),
            0 if any(year in (record.get("url") or "") for year in ("2024", "2025", "2026")) else 1,
            0 if record.get("date") else 1,
        )
    )
    if campus_uncapped:
        campus = [record for record in news if is_campus_source(record.get("url") or "")]
        outside = [record for record in news if not is_campus_source(record.get("url") or "")]
        dropped_cap = max(0, len(outside) - outside_cap)
        selected = campus + outside[:outside_cap]
    else:
        campus = []
        outside = news
        dropped_cap = max(0, len(news) - outside_cap)
        selected = news[:outside_cap]
    kept_news = []
    blocked_hosts: set[str] = set()
    for index, record in enumerate(selected, start=1):
        if index == 1 or index % 25 == 0:
            print(f"  opening page {index} of {len(selected)}", flush=True)
        url = record.get("url") or ""
        if not url.startswith("https://"):
            continue
        status, body = http_cache.get_bytes(url, _cache_month(url, month), "v1-page-" + url)
        if status != 200 or not body:
            continue
        if _blocked_page(body):
            host = scoring.host_of(url)
            if host not in blocked_hosts:
                blocked_hosts.add(host)
                notes.append(f"Incapsula wall on {host}")
            continue
        text = html_to_text(body)
        lowered = text.lower()
        mentions_school = (
            "michigan state" in lowered
            or "college of human medicine" in lowered
            or "college of osteopathic medicine" in lowered
            or "college of nursing" in lowered
            or "henry ford" in lowered
        )
        if _on_msu_site(url):
            if len(text) < 400 or not (mentions_school or re.search(r"\bmsu\b", lowered)):
                continue
        elif is_campus_source(url):
            # EurekAlert and Newswise are not a college site. The page itself has to name MSU.
            if "michigan state" not in lowered and re.search(r"\bmsu\b", lowered) is None:
                continue
        elif not mentions_school:
            continue
        elif "college of human medicine" not in lowered and "michigan state" not in lowered and re.search(r"\bmsu\b", lowered) is None:
            continue
        published = page_date(body) or record.get("date")
        if not published or not fetchers.in_window(published):
            continue
        title = record.get("title") or ""
        if not title:
            raw = body.decode("utf-8", errors="replace")
            match = re.search(r"<title>(.*?)</title>", raw, flags=re.I | re.S)
            title = clean(match.group(1)) if match else ""
        title = re.sub(r"\s*\|[^|]{0,80}$", "", title).strip()
        generic_titles = {
            "news",
            "msutoday",
            "michigan state university",
            "college of human medicine",
            "college of osteopathic medicine",
            "college of nursing",
        }
        if not title or len(title) < 12 or title.lower() in generic_titles:
            continue
        record = dict(record)
        record["title"] = title
        record["date"] = published
        record["page_text"] = text[:8000]
        record["needs_page"] = False
        record["page_ok"] = True
        kept_news.append(record)
    notes.append(
        f"News pages confirmed {len(kept_news)} of {len(selected)}; "
        f"campus {len(campus)} outside {min(len(outside), outside_cap)} capped {dropped_cap}"
    )
    return others + kept_news


def merge_records(records: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    order: list[str] = []
    for record in records:
        doi = (record.get("doi") or "").lower()
        if record.get("kind") == "news":
            key = "news:" + norm_title(record.get("title") or record.get("url") or "")
        elif doi:
            key = "doi:" + doi
        elif record.get("pmid"):
            key = "pmid:" + record["pmid"]
        elif record.get("award_id"):
            key = "award:" + record["award_id"]
        else:
            key = "title:" + (record.get("kind") or "") + ":" + norm_title(record.get("title") or "")
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(record)

    merged = []
    for key in order:
        merged.append(_merge_group(groups[key]))
    return _attach_news(merged)


def _merge_group(group: list[dict]) -> dict:
    priority = {"pubmed": 0, "europepmc": 1, "crossref": 2, "reporter": 0, "nsf": 1, "openalex": 3, "medrxiv": 4, "biorxiv": 5, "usaspending": 3, "gdelt": 4, "eurekalert": 4, "wayback": 5, "websearch": 4}
    group = sorted(group, key=lambda record: priority.get(record.get("origin"), 9))
    base = dict(group[0])
    base["origins"] = []
    sources = []
    pub_types = []
    for record in group:
        base["origins"].append(record.get("origin"))
        pub_types.extend(record.get("pub_types") or [])
        if not base.get("doi") and record.get("doi"):
            base["doi"] = record["doi"]
        if not base.get("pmid") and record.get("pmid"):
            base["pmid"] = record["pmid"]
        if not base.get("issn") and record.get("issn"):
            base["issn"] = record["issn"]
        if not base.get("journal") and record.get("journal"):
            base["journal"] = record["journal"]
        if record.get("amount") and not base.get("amount"):
            base["amount"] = record["amount"]
        if record.get("award_id") and not base.get("award_id"):
            base["award_id"] = record["award_id"]
        if record.get("dept_type") and not base.get("dept_type"):
            base["dept_type"] = record["dept_type"]
        if record.get("page_text") and not base.get("page_text"):
            base["page_text"] = record["page_text"]
        url = record.get("url") or ""
        if url.startswith("https://") and url not in {source["url"] for source in sources}:
            sources.append({"name": record.get("source_name") or "Source", "url": url, "origin": record.get("origin")})
        authors = record.get("authors") or []
        if authors and sum(len(author.get("affiliations") or []) for author in authors) > sum(len(author.get("affiliations") or []) for author in base.get("authors") or []):
            base["authors"] = authors
    base["pub_types"] = sorted(set(pub_types))
    base["source_stubs"] = sources
    if any(risk_kind(record) for record in group):
        base["kind"] = "risk"
        base["risk_kind"] = next(risk_kind(record) for record in group if risk_kind(record))
    return base


def _attach_news(records: list[dict]) -> list[dict]:
    papers = [record for record in records if record.get("kind") in {"publication", "preprint", "risk"}]
    news = [record for record in records if record.get("kind") == "news"]
    grants = [record for record in records if record.get("kind") == "grant"]
    used = set()
    for index, story in enumerate(news):
        best = None
        best_score = 0.0
        for paper in papers:
            score = similar(story.get("title") or "", paper.get("title") or "")
            if score > best_score:
                best_score = score
                best = paper
        if best is None or best_score < 0.62:
            continue
        if story.get("date") and best.get("date"):
            try:
                gap = abs((date.fromisoformat(story["date"]) - date.fromisoformat(best["date"])).days)
            except ValueError:
                gap = 0
            if gap > 60:
                continue
        for source in story.get("source_stubs") or []:
            urls = {item["url"] for item in best.get("source_stubs") or []}
            if source["url"] not in urls:
                best.setdefault("source_stubs", []).append(source)
        if story.get("page_text") and not best.get("page_text"):
            best["page_text"] = story["page_text"]
        used.add(index)
    kept_news = [story for index, story in enumerate(news) if index not in used]
    return papers + grants + kept_news


def _people_for(record: dict, reference: dict) -> tuple[list[dict], bool]:
    classified = []
    for author in record.get("authors") or []:
        match = reference_data.classify_author(author.get("name") or "", author.get("affiliations") or [], reference)
        if match is None:
            continue
        match["corresponding"] = bool(author.get("corresponding"))
        classified.append(match)
    strong = [author for author in classified if author["confidence"] != "low"]
    hfh = False
    for author in record.get("authors") or []:
        blob = " ".join(author.get("affiliations") or [])
        if reference_data.henry_ford_mentioned(blob) and (reference_data.mentions_msu(blob) or reference_data.colleges_in(blob)):
            hfh = True
    page = record.get("page_text") or ""
    if page and reference_data.henry_ford_mentioned(page) and (
        reference_data.mentions_msu(page) or reference_data.colleges_in(page)
    ):
        hfh = True
    if strong:
        for author in record.get("authors") or []:
            people = reference_data.lookup_person(author.get("name") or "", reference)
            if len(people) == 1 and people[0]["henry_ford"] == "hfh-employee":
                hfh = True
                if not any(item["name"] == people[0]["name"] for item in strong):
                    strong.append(
                        {
                            "name": people[0]["name"],
                            "college": people[0]["college"],
                            "department": people[0]["department"],
                            "confidence": "medium",
                            "henry_ford": "hfh-employee",
                            "in_reference": True,
                            "matched_reference": True,
                            "evidence": "hfh-on-msu-item",
                            "corresponding": bool(author.get("corresponding")),
                            "affiliations": author.get("affiliations") or [],
                        }
                    )
    return (strong or classified), hfh


def _grant_fallback(record: dict, reference: dict) -> list[dict]:
    dept_type = (record.get("dept_type") or "").upper()
    org_blob = " ".join(" ".join(author.get("affiliations") or []) for author in record.get("authors") or [])
    college = None
    if "OSTEOPATH" in org_blob.upper():
        college = "Osteopathic Medicine"
    elif "NURSING" in dept_type or "COLLEGE OF NURSING" in org_blob.upper():
        college = "Nursing"
    elif "SCHOOLS OF OSTEOPATHY" in dept_type:
        college = "Osteopathic Medicine"
    elif "SCHOOLS OF NURSING" in dept_type:
        college = "Nursing"
    elif "SCHOOLS OF MEDICINE" in dept_type:
        college = "Human Medicine"
    authors = []
    for author in record.get("authors") or []:
        people = reference_data.lookup_person(author.get("name") or "", reference)
        if len(people) == 1:
            person = people[0]
            if person["henry_ford"] == "hfh-employee":
                continue
            authors.append(
                {
                    "name": person["name"],
                    "college": person["college"],
                    "department": person["department"],
                    "confidence": "medium",
                    "henry_ford": person["henry_ford"],
                    "in_reference": True,
                    "matched_reference": True,
                    "evidence": "grant-pi",
                    "corresponding": True,
                    "affiliations": author.get("affiliations") or [],
                }
            )
            college = person["college"]
        elif college:
            authors.append(
                {
                    "name": clean(author.get("name") or ""),
                    "college": college,
                    "department": "College-level",
                    "confidence": "medium",
                    "henry_ford": None,
                    "in_reference": False,
                    "matched_reference": False,
                    "evidence": "nih-dept-type",
                    "corresponding": True,
                    "affiliations": author.get("affiliations") or [],
                }
            )
    if not authors and college:
        authors.append(
            {
                "name": "",
                "college": college,
                "department": "College-level",
                "confidence": "low",
                "henry_ford": None,
                "in_reference": False,
                "matched_reference": False,
                "evidence": "nih-dept-type",
                "corresponding": False,
                "affiliations": [],
            }
        )
    return [author for author in authors if author["name"] or author["college"]]


def _news_authors(record: dict, reference: dict, college: str) -> list[dict]:
    text = ((record.get("title") or "") + " " + (record.get("page_text") or "")).lower()
    # A byline is the writer, not the person the story is about.
    text = re.sub(
        r"\bby:?\s+[a-z][a-z'’.\-]+(?:\s+[a-z][a-z'’.\-]+){0,4}(?:,\s*[a-z][a-z'’.\-]+(?:\s+[a-z][a-z'’.\-]+){0,4}){0,6}",
        " ",
        text,
    )
    found = []
    for person in reference["people"]:
        if person["college"] != college:
            continue
        full = person["full"]
        if len(full) < 6:
            continue
        if full not in text:
            continue
        if person["henry_ford"] == "hfh-employee" and "michigan state" not in text and "college of" not in text:
            continue
        found.append(
            {
                "name": person["name"],
                "college": person["college"],
                "department": person["department"],
                "confidence": "medium",
                "henry_ford": person["henry_ford"],
                "in_reference": True,
                "matched_reference": True,
                "evidence": "news-page",
                "corresponding": False,
                "affiliations": [],
            }
        )
        if len(found) >= 6:
            break
    return found


def build_sources(record: dict, journal_tier: int) -> list[dict]:
    stubs = record.get("source_stubs") or []
    sources = []
    for stub in stubs:
        url = stub["url"]
        origin = stub.get("origin")
        if origin in {"pubmed", "openalex", "europepmc", "medrxiv", "biorxiv", "crossref"} and record.get("doi"):
            name = record.get("journal") or stub["name"]
            tier = journal_tier
            url = "https://doi.org/" + record["doi"].lower()
        elif origin in {"reporter"}:
            name = "NIH RePORTER"
            tier = 3
        elif origin in {"nsf"}:
            name = "NSF Award Search"
            tier = 3
        elif origin in {"usaspending"}:
            name = "USAspending"
            tier = 3
        elif origin in {"gdelt", "wayback"} or record.get("kind") in {"news"}:
            name = stub["name"]
            tier = scoring.news_tier(url)
            if scoring.is_owned(url):
                tier = 3
                host = scoring.host_of(url)
                if host.endswith("msu.edu"):
                    name = "Michigan State University"
                elif "henryfordmsu" in host:
                    name = "Henry Ford Health + MSU"
                elif "eurekalert" in host:
                    name = "EurekAlert"
        else:
            name = stub["name"] or record.get("journal") or "Source"
            tier = journal_tier if record.get("journal") else 3
        if not url.startswith("https://"):
            continue
        if any(source["url"] == url for source in sources):
            continue
        sources.append({"name": clean(name) or "Source", "url": url, "tier": tier})
    sources.sort(key=lambda source: (source["tier"], source["name"]))
    deduped = []
    seen_urls = set()
    for source in sources:
        if source["url"] in seen_urls:
            continue
        seen_urls.add(source["url"])
        deduped.append(source)
    return deduped[:5]


def select_people(authors: list[dict]) -> list[dict]:
    named = [author for author in authors if author.get("name")]
    if len(named) <= 6:
        return named
    chosen = []
    for author in named:
        if author is named[0] or author is named[-1] or author.get("corresponding"):
            if author not in chosen:
                chosen.append(author)
    for author in named:
        if author not in chosen:
            chosen.append(author)
        if len(chosen) >= 6:
            break
    return chosen[:6]


_SPEAKER_STOP = {
    "michigan", "state", "university", "college", "medicine", "nursing", "health",
    "ford", "henry", "researchers", "scientists", "officials", "study", "team",
    "authors", "department", "school", "human", "osteopathic", "msu", "today",
    "news", "the", "and", "grand", "rapids", "flint", "detroit", "lansing",
    "novi", "traverse", "marquette", "east", "west", "city",
}
_ROLE_WORDS = {
    "administrator", "programs", "program", "student", "students", "director",
    "professor", "campus", "clinical", "upper", "peninsula", "manager",
    "coordinator", "officer", "president", "dean", "chair", "doctor", "dr",
    "ceo", "assistant", "associate", "medical", "society", "honor", "chief",
    "executive", "spokesperson", "representative", "contact", "information",
}
_NAME = r"[A-Z][A-Za-z'’\-]{1,30}(?:\s+[A-Z][A-Za-z'’\-]{1,30}){1,3}"
_WORDS = r"[^\"“”]{20,320}"


def _good_speaker(name: str) -> bool:
    parts = [part.strip(".").lower() for part in name.split() if part.strip(".")]
    if len(parts) < 2 or len(parts) > 4:
        return False
    if any(part in _SPEAKER_STOP or part in _ROLE_WORDS for part in parts):
        return False
    return True


def _person_name(span: str) -> str | None:
    """The personal name that ends an attribution, after a job title."""
    matches = []
    for match in re.finditer(_NAME, span or ""):
        parts = clean(match.group(0)).split()
        while parts and parts[0].lower().strip(".") in _ROLE_WORDS:
            parts = parts[1:]
        candidate = " ".join(parts)
        if _good_speaker(candidate):
            matches.append((match.end(), len(candidate), candidate))
    if not matches:
        return None
    end = max(item[0] for item in matches)
    ending = [item for item in matches if item[0] == end]
    return max(ending, key=lambda item: item[1])[2]


def _resolve_speaker(span: str, page_text: str) -> str | None:
    named = _person_name(span)
    if named:
        return named
    tokens = re.findall(r"\b[A-Z][a-z'’\-]{2,}\b", span or "")
    if not tokens:
        return None
    last = tokens[-1]
    if last.lower() in _SPEAKER_STOP or last.lower() in _ROLE_WORDS:
        return None
    full = set(re.findall(rf"\b([A-Z][a-z'’\-]+ {re.escape(last)})\b", page_text or ""))
    if len(full) != 1:
        return None
    candidate = next(iter(full))
    if _good_speaker(candidate):
        return candidate
    return None


def _accept_quote(words: str, speaker: str | None, text: str) -> tuple[str, str] | None:
    words = clean(words).strip(" ,;:")
    if not speaker or len(words) < 20 or words not in clean(text):
        return None
    if any(bit in words.lower() for bit in ("cookie", "javascript", "subscribe", "all rights reserved")):
        return None
    return speaker, words


def _quote_near_college(text: str, start: int) -> bool:
    window = text[max(0, start - 700) : start + 700].lower()
    return any(
        phrase in window
        for phrase in (
            "college of human medicine",
            "college of osteopathic medicine",
            "college of nursing",
            "human medicine",
            "osteopathic medicine",
        )
    )


def extract_quote(page_text: str) -> tuple[str, str] | None:
    """The earliest sentence that the page quotes and attributes. Nothing is filled in."""
    text = page_text or ""
    patterns = (
        (re.compile(r'[\"“”]([^\"“”]{20,320})[\"“”]\s*,?\s*(?:said|says)\s+([^\"“”.]{2,180})'), 1, 2),
        (re.compile(r'[\"“”]([^\"“”]{20,320})[\"“”]\s*,?\s*([A-Z][^\"“”.]{1,80}?)\s+(?:said|says)\b'), 1, 2),
        (re.compile(rf'({_NAME})\s+(?:said|says)\s*,?\s*[\"“”]({_WORDS})[\"“”]'), 2, 1),
        (re.compile(rf'[Aa]ccording to\s+({_NAME})\s*,?\s*[\"“”]({_WORDS})[\"“”]'), 2, 1),
    )
    found = []
    for pattern, words_group, speaker_group in patterns:
        for match in pattern.finditer(text):
            accepted = _accept_quote(
                match.group(words_group),
                _resolve_speaker(match.group(speaker_group), text),
                text,
            )
            if accepted and _quote_near_college(text, match.start()):
                found.append((match.start(), accepted))
    if not found:
        return None
    found.sort(key=lambda item: item[0])
    start, accepted = found[0]
    return accepted[0], accepted[1], start


def _lead_sentences(page_text: str, people: list[str]) -> list[tuple[bool, str, int]]:
    stripped = re.sub(r'[\"“][^\"“”]{0,400}[\"”]', " ", page_text or "")
    skip_bits = (
        "cookie", "subscribe", "javascript", "all rights reserved", "skip to",
        "newsletter", "share this", "trinity audio", "published:", "updated:",
        "for more information", "all rights", "sign up", "privacy policy",
        "privacy statement", "site map", "site accessibility", "nondiscrimination",
        "read time", "spartans will", "call msu",
    )
    verbs = (
        " is ", " are ", " was ", " were ", " has ", " have ", " had ", " will ",
        " said ", " says ", " announced ", " found ", " reported ", " launched ",
        " named ", " received ", " offers ", " showed ", " shows ", " developed ",
        " plans ", " encouraged ", " describes ", " described ", " earned ",
        " helps ", " helped ", " welcomed ", " matched ", " approved ",
        " celebrated ", " expanded ", " ranked ", " made ",
    )
    college_phrase = (
        "college of human medicine",
        "college of osteopathic medicine",
        "college of nursing",
        "human medicine",
        "osteopathic medicine",
    )
    found = []
    for sentence in re.split(r"(?<=[a-z0-9][.!?])\s+(?=[A-Z])", stripped):
        sentence = clean(sentence)
        if sentence.count("|") >= 2:
            continue
        if re.match(r"^\d{1,2},\s+20\d{2}\b", sentence):
            continue
        lowered = sentence.lower()
        if lowered.startswith(("back row", "front row", "photo ", "pictured", "from left", "more information")):
            continue
        if any(bit in lowered for bit in skip_bits):
            continue
        names_college = any(phrase in lowered for phrase in college_phrase)
        if len(sentence) < 40 or len(sentence) > (700 if names_college else 480):
            continue
        if (" said " in f" {lowered} " or " says " in f" {lowered} ") and not names_college:
            continue
        if not any(verb in f" {lowered} " for verb in verbs):
            continue
        last_names = [person.split()[-1].lower() for person in people if person.split()]
        mentioned = (
            names_college
            or "michigan state" in lowered
            or "college of" in lowered
            or re.search(r"\bmsu\b", lowered) is not None
            or any(re.search(rf"\b{re.escape(name)}\b", lowered) for name in last_names)
        )
        if not mentioned:
            continue
        if sentence[-1] not in ".!?":
            sentence += "."
        found.append((names_college, sentence, (page_text or "").find(sentence[:40])))
    return found


def _choose_lead(page_text: str, people: list[str], quote_at: int | None) -> str:
    found = _lead_sentences(page_text, people)
    pool = [item for item in found if item[0]] or found
    if not pool:
        return ""
    if quote_at is None:
        return pool[0][1]
    located = [item for item in pool if item[2] >= 0]
    return min(located or pool, key=lambda item: abs(item[2] - quote_at))[1]


def _factual_lead(page_text: str, outlet: str, college_full: str, people: list[str]) -> str:
    lead = _choose_lead(page_text, people, None)
    if lead:
        return lead
    if people:
        who = people[0] if len(people) == 1 else f"{people[0]} and colleagues"
        return f"{outlet} published a story involving {who} at the {college_full}."
    return f"{outlet} published a story involving the {college_full}."


def summarize(kind: str, college: str, department: str, people: list[str], journal: str, outlet: str, amount, risk: str | None, page_text: str = "") -> str:
    full = reference_data.COLLEGE_FULL[college]
    if people:
        who = people[0] if len(people) == 1 else f"{people[0]} and colleagues"
    else:
        who = "Researchers"
    where = f"at the {full}" if department == "College-level" else f"in {department} at the {full}"
    if risk:
        label = {"retraction": "retraction", "expression of concern": "expression of concern", "correction": "correction"}.get(risk, "correction")
        return (
            f"A {label} notice was published for work involving {who} {where}. "
            "The notice is recorded as negative coverage, with no judgment added beyond what the source says."
        )
    if kind == "grant":
        money = f"${amount:,}" if isinstance(amount, int) else "an award"
        agency = outlet or "The funder"
        return f"{agency} recorded {money} for {who} {where}. This file uses the public award record and does not add results beyond that notice."
    if kind == "appointment" and not page_text:
        return f"{outlet} announced a leadership appointment involving {who} {where}."
    if kind == "award" and not page_text:
        return f"{outlet} reported an honor for {who} {where}."
    if kind in {"news", "press-release", "appointment", "award"}:
        found = extract_quote(page_text)
        quote_at = found[2] if found else None
        lead = _choose_lead(page_text, people, quote_at) or _factual_lead(page_text, outlet, full, people)
        if found:
            speaker_last = found[0].split()[-1].lower()
            window = (page_text or "")[max(0, found[2] - 250) : found[2] + 250]
            if speaker_last not in lead.lower() and lead[:40] not in window:
                found = None
                lead = _choose_lead(page_text, people, None) or lead
        if not found:
            return lead
        speaker, words = found[0], found[1]
        attribution = f'{speaker} said "{words}"'
        if attribution in lead:
            return lead
        return f"{lead} {attribution}."
    journal_name = journal or "a scholarly journal"
    return f"{who} {where} published a paper in {journal_name}."


def passes_threshold(score: int, hfh: bool, is_risk: bool, threshold: int, item_type: str = "") -> bool:
    if is_risk or hfh or item_type in {"news", "press-release"}:
        return True
    return score >= threshold


def to_item(record: dict, reference: dict, threshold: int, stats: dict) -> dict | None:
    kind = record.get("kind") or "publication"
    risk = risk_kind(record)
    authors, hfh = _people_for(record, reference)
    if kind == "grant" and not any(author["confidence"] != "low" for author in authors):
        authors = _grant_fallback(record, reference) or authors
        if any(reference_data.henry_ford_mentioned(" ".join(author.get("affiliations") or [])) for author in record.get("authors") or []):
            hfh = True
    if kind == "news":
        page = (record.get("title") or "") + " " + (record.get("page_text") or "")
        hits = reference_data.colleges_in(page)
        college = hits[0] if hits else None
        if college is None:
            department = reference_data.department_in(page, reference)
            if department and department.get("is_unit") and len(department["colleges"]) == 1:
                college = department["colleges"][0]
        if college is None:
            college = official_college(record)
        if college is None:
            stats["dropped_not_in_scope"] += 1
            return None
        authors = _news_authors(record, reference, college) or [
            {
                "name": "",
                "college": college,
                "department": "College-level",
                "confidence": "medium",
                "in_reference": True,
                "evidence": "news-college",
            }
        ]
    named_authors = [author for author in authors if author.get("name")]
    strong = [author for author in named_authors if author.get("confidence") != "low"]
    if kind == "grant":
        amount = record.get("amount")
        important = isinstance(amount, int) and amount >= 1_000_000
    else:
        important = False
    journal = record.get("journal") or ""
    citedness = None
    provisional = scoring.journal_tier(journal, None) if journal else 3
    in_scope = bool(strong) or bool(risk) or hfh or provisional == 1 or kind == "news"
    if kind in {"publication", "preprint", "risk"} and journal and kind != "preprint" and in_scope:
        citedness = citedness_lookup(record.get("issn") or "", journal)
    tier, type_points, significance = 3, 0, 0
    if risk:
        tier = scoring.journal_tier(journal, citedness) if journal else 3
        type_points = 0
        significance = 12
    elif kind == "grant":
        tier = 3
        amount = record.get("amount")
        if isinstance(amount, int) and amount >= 1_000_000:
            type_points, significance = 25, 12
        elif isinstance(amount, int) and amount >= 250_000:
            type_points, significance = 0, 10
        else:
            type_points, significance = 0, 4
        important = type_points == 25
    elif kind in {"publication", "preprint"}:
        if record.get("kind") == "preprint" or (record.get("pub_types") and "preprint" in record.get("pub_types")):
            tier, type_points, significance = 3, 0, 0
        else:
            tier, type_points, significance = scoring.publication_points(journal, record.get("title") or "", citedness)
        important = tier == 1
    else:
        # News and pages. Tier is filled in after sources exist.
        tier = 3
    if kind != "news" and not strong and not (important or risk or hfh):
        stats["dropped_not_in_scope"] += 1
        return None
    if not named_authors and kind != "news":
        if not (risk or hfh or important):
            stats["dropped_not_in_scope"] += 1
            return None
    chosen = select_people(strong or named_authors)
    if not chosen and kind != "news":
        stats["dropped_not_in_scope"] += 1
        return None
    if kind == "news" and not chosen:
        college = authors[0]["college"]
        department = "College-level"
        confidence = "medium"
    else:
        lead = chosen[0]
        college = lead["college"]
        department = lead.get("department") or "College-level"
        confidence = "high" if any(author.get("confidence") == "high" for author in chosen) else "medium"
        if all(author.get("confidence") == "low" for author in chosen):
            confidence = "low"
    if confidence == "low" and kind != "news" and not (important or risk or hfh):
        stats["dropped_not_in_scope"] += 1
        return None
    sources = build_sources(record, tier if kind in {"publication", "preprint", "risk"} else 3)
    if not sources:
        stats["dropped_unverified"] += 1
        return None
    if kind not in {"publication", "preprint", "risk", "grant"}:
        best_tier = min(source["tier"] for source in sources)
        title = record.get("title") or ""
        if scoring.is_major_honor(title):
            type_points, significance, item_type = 25, 12, "award"
        elif scoring.is_leadership(title):
            type_points, significance, item_type = 12, 8, "appointment"
        elif best_tier == 1:
            type_points, significance, item_type = 25, 12, "news"
        elif best_tier == 2:
            type_points, significance, item_type = 12, 8, "news"
        elif all(scoring.is_owned(source["url"]) for source in sources):
            type_points, significance, item_type = 0, 3, "press-release"
        else:
            type_points, significance, item_type = 0, 3, "news"
        tier = best_tier
    elif risk:
        item_type = "risk"
    elif kind == "grant":
        item_type = "grant"
    else:
        item_type = "publication"
    if item_type == "publication":
        for source in sources:
            if record.get("doi") and source["url"] == "https://doi.org/" + record["doi"].lower():
                source["tier"] = tier
                source["name"] = clean(journal) or source["name"]
    news_tiers = [source["tier"] for source in sources if not scoring.is_owned(source["url"])]
    if item_type != "risk":
        if 1 in news_tiers:
            type_points = max(type_points, 25)
            significance = max(significance, 12)
        elif 2 in news_tiers and item_type in {"publication", "news", "press-release", "grant"}:
            type_points = max(type_points, 12)
            significance = max(significance, 8)
    best_source_tier = min(source["tier"] for source in sources)
    if item_type == "publication":
        best_source_tier = min(best_source_tier, tier)
    if item_type == "risk":
        type_points = 0
        significance = 12
        if journal:
            best_source_tier = min(best_source_tier, tier)
    score, reason = scoring.score_parts(best_source_tier, type_points, sources, significance)
    if not passes_threshold(score, hfh, item_type == "risk", threshold, item_type):
        stats["dropped_low_score"] += 1
        return None
    people = []
    for author in chosen:
        name = clean(author.get("name") or "")
        if name and name not in people:
            people.append(name)
    outlet = sources[0]["name"]
    summary = summarize(
        item_type,
        college,
        department,
        people,
        journal,
        outlet,
        record.get("amount"),
        risk if item_type == "risk" else None,
        record.get("page_text") or "",
    )
    item = {
        "college": college,
        "department": department or "College-level",
        "people": people,
        "type": item_type,
        "headline": clean(record.get("title") or "")[:500],
        "summary": summary,
        "sources": [{"name": source["name"], "url": source["url"], "tier": source["tier"]} for source in sources],
        "score": score,
        "score_reason": reason,
        "flag": "risk" if item_type == "risk" else "none",
        "confidence": confidence if confidence in {"high", "medium", "low"} else "medium",
        "_date": record.get("date"),
        "_doi": (record.get("doi") or "").lower(),
        "_pmid": record.get("pmid") or "",
        "_award": record.get("award_id") or "",
        "_origin": ",".join(record.get("origins") or [record.get("origin") or ""]),
        "_hfh": hfh,
        "_new_people": [
            author for author in chosen
            if author.get("name") and not author.get("in_reference") and author.get("confidence") != "low"
        ],
    }
    if item_type in {"news", "press-release"}:
        found = extract_quote(record.get("page_text") or "")
        if found:
            item["_quote"] = f'{found[0]} said "{found[1]}"'
    if hfh:
        item["categories"] = ["Henry Ford Health + MSU"]
    if not item["headline"] or not item["_date"]:
        stats["dropped_not_in_scope"] += 1
        return None
    return item


def verify_items(items: list[dict], month: str, notes: list[str]) -> list[dict]:
    if not items:
        return items
    risk_indexes = [index for index, item in enumerate(items) if item["flag"] == "risk"]
    other = [index for index, item in enumerate(items) if item["flag"] != "risk"]
    sample = random.Random(month).sample(other, k=min(10, len(other)))
    must = set(risk_indexes + sample)
    # Grants and news are few and their pages are the whole claim.
    for index, item in enumerate(items):
        if item["type"] in {"grant", "news", "press-release", "appointment", "award"}:
            must.add(index)
    failed = set()
    for index in sorted(must):
        item = items[index]
        ok = False
        for source in item["sources"]:
            status, body = http_cache.get_bytes(source["url"], _cache_month(source["url"], month), "v2-verify-" + source["url"])
            host = scoring.host_of(source["url"])
            if status == 200 and body:
                if item["type"] == "publication" or host in {"doi.org", "dx.doi.org"}:
                    ok = True
                    break
                text = html_to_text(body).lower()
                headline = item["headline"].lower()[:40]
                if (
                    "michigan state" in text
                    or "college of human medicine" in text
                    or "college of osteopathic medicine" in text
                    or "college of nursing" in text
                    or (headline and headline in text)
                ):
                    ok = True
                    break
            if host in {"doi.org", "dx.doi.org"} and status in {401, 403}:
                # The publisher blocked the fetch. PubMed, OpenAlex, or Europe PMC already
                # confirmed the DOI, so keep the canonical link and record the wall.
                if item.get("_pmid"):
                    pubmed = f"https://pubmed.ncbi.nlm.nih.gov/{item['_pmid']}/"
                    pstatus, pbody = http_cache.get_bytes(pubmed, month, "v2-verify-" + pubmed)
                    if pstatus == 200 and pbody:
                        ok = True
                        break
                elif item["type"] in {"publication", "risk"}:
                    ok = True
                    notes.append(f"Bot wall on {source['url']}")
                    break
        if not ok:
            failed.add(index)
    notes.append(f"Re-opened {len(must)} items; dropped {len(failed)}")
    return [item for index, item in enumerate(items) if index not in failed]


def forget_month(seen: dict, month: str) -> None:
    prefix = month.replace("-", "")
    for bucket in seen.values():
        if not isinstance(bucket, dict):
            continue
        for key, item_id in list(bucket.items()):
            if isinstance(item_id, str) and item_id.startswith(prefix):
                del bucket[key]


def already_seen(item: dict, seen: dict) -> bool:
    doi = item.get("_doi") or ""
    if doi and doi in seen.get("dois", {}):
        return True
    pmid = item.get("_pmid") or ""
    if pmid and pmid in seen.get("pmids", {}):
        return True
    award = item.get("_award") or ""
    if award and award in seen.get("awards", {}):
        return True
    for source in item["sources"]:
        if source["url"] in seen.get("urls", {}):
            return True
    title_key = norm_title(item["headline"])
    if item["type"] != "publication" and title_key and title_key in seen.get("titles", {}):
        return True
    return False


def remember(item: dict, seen: dict) -> None:
    item_id = item["id"]
    if item.get("_doi"):
        seen.setdefault("dois", {})[item["_doi"]] = item_id
    if item.get("_pmid"):
        seen.setdefault("pmids", {})[item["_pmid"]] = item_id
    if item.get("_award"):
        seen.setdefault("awards", {})[item["_award"]] = item_id
    for source in item["sources"]:
        seen.setdefault("urls", {})[source["url"]] = item_id
    title_key = norm_title(item["headline"])
    if title_key:
        seen.setdefault("titles", {})[title_key] = item_id


def public_item(item: dict) -> dict:
    payload = {
        "id": item["id"],
        "college": item["college"],
        "department": item["department"],
        "people": item["people"],
        "type": item["type"],
        "headline": item["headline"],
        "summary": item["summary"],
        "sources": item["sources"],
        "score": item["score"],
        "score_reason": item["score_reason"],
        "flag": item["flag"],
        "confidence": item["confidence"],
    }
    if item.get("categories"):
        payload["categories"] = item["categories"]
    return payload


def write_days(month: str, items: list[dict]) -> None:
    year = month[:4]
    folder = DATA_ITEMS / year
    folder.mkdir(parents=True, exist_ok=True)
    for path in folder.glob(f"{month}-*.json"):
        if path.name.endswith(".sample.json"):
            continue
        day = path.name[:10]
        if day <= WINDOW_END:
            path.unlink()
    by_date: dict[str, list] = {}
    for item in items:
        by_date.setdefault(item["_date"], []).append(item)
    for day, day_items in by_date.items():
        if not (WINDOW_START <= day <= WINDOW_END) or day[:7] != month:
            continue
        day_items.sort(key=lambda entry: (-entry["score"], entry["headline"]))
        for index, item in enumerate(day_items, start=1):
            item["id"] = day.replace("-", "") + f"-{index:03d}"
        save_json(
            folder / f"{day}.json",
            {"date": day, "items": [public_item(item) for item in day_items]},
        )


def month_list() -> list[str]:
    months = []
    year, month = 2024, 1
    while (year, month) <= (2026, 12):
        months.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            month = 1
            year += 1
    return months


def ensure_progress() -> dict:
    progress = load_json(BACKFILL / "progress.json", {})
    progress.setdefault("window", {"start": WINDOW_START, "end": WINDOW_END})
    progress.setdefault("threshold_by_year", {"2024": 25, "2025": 25, "2026": 25})
    months = progress.setdefault("months", {})
    for month in month_list():
        months.setdefault(month, {"status": "pending"})
    return progress


def run_month(month: str, force: bool = False) -> dict:
    print(f"=== {month} ===", flush=True)
    reference = reference_data.load_reference()
    progress = ensure_progress()
    seen = load_json(BACKFILL / "seen.json", {})
    for key in ("dois", "pmids", "urls", "titles", "awards"):
        if not isinstance(seen.get(key), dict):
            seen[key] = {}
    people_doc = load_json(BACKFILL / "people-found-not-in-reference.json", {"people": []})
    pending = load_json(BACKFILL / "pending.json", {})
    if force:
        forget_month(seen, month)
        people_doc["people"] = [person for person in people_doc.get("people", []) if not str(person.get("date", "")).startswith(month)]
    carried = pending.pop(month, [])
    notes = [f"Carried from earlier queries: {len(carried)}"]
    records = list(carried)
    institution = fetchers.openalex_institution(month)
    notes.append(f"OpenAlex institution {institution}")
    jobs = [
        ("pubmed", lambda: fetchers.fetch_pubmed(month)),
        ("openalex", lambda: fetchers.fetch_openalex(month, institution)),
        ("europepmc", lambda: fetchers.fetch_europepmc(month)),
        ("reporter", lambda: fetchers.fetch_reporter(month)),
        ("biorxiv", lambda: fetchers.fetch_biorxiv(month)),
        ("crossref", lambda: fetchers.fetch_crossref_risk(month)),
        ("nsf", lambda: fetchers.fetch_nsf(month)),
        ("usaspending", lambda: fetchers.fetch_usaspending(month)),
        ("gdelt", lambda: fetchers.fetch_gdelt(month)),
        ("courtlistener", lambda: fetchers.fetch_courtlistener(month)),
    ]
    origin_counts: dict[str, int] = {}
    for name, job in jobs:
        try:
            found, job_notes = job()
            notes.extend(job_notes)
            origin_counts[name] = len(found)
            records.extend(found)
            print(f"  {name}: {len(found)}", flush=True)
        except Exception as exc:
            notes.append(f"{name} failed: {exc}")
            print(f"  {name} failed: {exc}", flush=True)
            traceback.print_exc()
    try:
        discovered = discover_news(month, notes)
        origin_counts["wayback"] = len(discovered)
        records.extend(discovered)
    except Exception as exc:
        notes.append(f"wayback failed: {exc}")
    try:
        records = confirm_pages(records, month, notes)
    except Exception as exc:
        notes.append(f"page confirm failed: {exc}")
        traceback.print_exc()

    in_month = []
    for record in records:
        published = record.get("date")
        if not isinstance(published, str) or not fetchers.in_window(published):
            continue
        if published[:7] == month:
            in_month.append(record)
        else:
            pending.setdefault(published[:7], []).append({key: value for key, value in record.items() if key != "page_text"})
    save_json(BACKFILL / "pending.json", pending)

    merged = merge_records(in_month)
    threshold = int(progress["threshold_by_year"].get(month[:4], 25))
    stats = {"dropped_low_score": 0, "dropped_not_in_scope": 0, "dropped_unverified": 0}
    items = []
    for record in merged:
        try:
            item = to_item(record, reference, threshold, stats)
        except Exception as exc:
            notes.append(f"score failed: {exc}")
            continue
        if item is None:
            continue
        if already_seen(item, seen):
            stats["dropped_not_in_scope"] += 1
            continue
        items.append(item)
    items = verify_items(items, month, notes)
    write_days(month, items)
    for item in items:
        remember(item, seen)
        for author in item.get("_new_people") or []:
            people_doc["people"].append(
                {
                    "name": author["name"],
                    "college": author["college"],
                    "department": author.get("department") or "College-level",
                    "evidence_url": item["sources"][0]["url"],
                    "date": item["_date"],
                }
            )
    # Dedupe people by name + college + date.
    deduped = []
    seen_people = set()
    for person in people_doc.get("people") or []:
        key = (person.get("name"), person.get("college"), person.get("date"))
        if key in seen_people:
            continue
        seen_people.add(key)
        deduped.append(person)
    people_doc["people"] = deduped
    by_type: dict[str, int] = {}
    by_college: dict[str, int] = {}
    for item in items:
        by_type[item["type"]] = by_type.get(item["type"], 0) + 1
        by_college[item["college"]] = by_college.get(item["college"], 0) + 1
    progress["months"][month] = {
        "status": "done",
        "started": progress["months"].get(month, {}).get("started") or now_iso(),
        "finished": now_iso(),
        "threshold": threshold,
        "candidates": len(records),
        "merged": len(merged),
        "kept": len(items),
        "dropped_low_score": stats["dropped_low_score"],
        "dropped_not_in_scope": stats["dropped_not_in_scope"],
        "dropped_unverified": stats["dropped_unverified"],
        "by_origin": origin_counts,
        "by_type": by_type,
        "by_college": by_college,
        "risk": sum(1 for item in items if item["flag"] == "risk"),
        "henry_ford": sum(1 for item in items if item.get("_hfh")),
        "notes": notes,
    }
    save_json(BACKFILL / "progress.json", progress)
    save_json(BACKFILL / "seen.json", seen)
    save_json(BACKFILL / "people-found-not-in-reference.json", people_doc)
    print(
        f"  kept {len(items)} dropped_low {stats['dropped_low_score']} "
        f"out_of_scope {stats['dropped_not_in_scope']}",
        flush=True,
    )
    return progress["months"][month]


def _gap_days(left: str, right: str) -> int | None:
    try:
        return abs((date.fromisoformat(left) - date.fromisoformat(right)).days)
    except ValueError:
        return None


def _load_archive() -> dict[Path, dict]:
    docs: dict[Path, dict] = {}
    for path in sorted(DATA_ITEMS.glob("*/*.json")):
        if path.name.endswith(".sample.json"):
            continue
        day = path.stem
        if day < WINDOW_START or day > WINDOW_END:
            continue
        docs[path] = load_json(path, {"date": day, "items": []})
    return docs


def _match_existing(item: dict, docs: dict[Path, dict], types: set[str], fuzzy: bool, threshold: float = 0.62) -> tuple[Path, dict] | None:
    headline = item.get("headline") or ""
    if not norm_title(headline):
        return None
    best: tuple[Path, dict] | None = None
    best_score = 0.0
    for path, document in docs.items():
        day = document.get("date") or path.stem
        gap = _gap_days(item.get("_date") or "", day)
        if gap is None or gap > 60:
            continue
        for existing in document.get("items") or []:
            if existing.get("type") not in types:
                continue
            if fuzzy:
                score = similar(headline, existing.get("headline") or "")
                if score >= threshold and score > best_score:
                    best_score = score
                    best = (path, existing)
            elif norm_title(existing.get("headline") or "") == norm_title(headline):
                return path, existing
    return best


def _merge_story_into(existing: dict, item: dict) -> bool:
    changed = False
    urls = {source.get("url") for source in existing.get("sources") or []}
    for source in item["sources"]:
        if source["url"] in urls or len(existing.get("sources") or []) >= 5:
            continue
        existing.setdefault("sources", []).append(
            {"name": source["name"], "url": source["url"], "tier": source["tier"]}
        )
        urls.add(source["url"])
        changed = True
    quote = item.get("_quote") or ""
    summary = existing.get("summary") or ""
    if quote and quote not in summary:
        existing["summary"] = summary.rstrip() + " " + quote + "."
        changed = True
    return changed


def _next_id(day: str, docs: dict[Path, dict]) -> str:
    prefix = day.replace("-", "")
    used = set()
    for document in docs.values():
        for existing in document.get("items") or []:
            item_id = existing.get("id") or ""
            if item_id.startswith(prefix + "-"):
                used.add(item_id)
    number = 1
    while f"{prefix}-{number:03d}" in used:
        number += 1
    return f"{prefix}-{number:03d}"


def _remember_urls(item: dict, seen: dict, item_id: str) -> None:
    for source in item["sources"]:
        seen.setdefault("urls", {})[source["url"]] = item_id
    title_key = norm_title(item.get("headline") or "")
    if title_key:
        seen.setdefault("titles", {})[title_key] = item_id


def _dedupe_people(people_doc: dict) -> None:
    deduped = []
    seen_people = set()
    for person in people_doc.get("people") or []:
        key = (person.get("name"), person.get("college"), person.get("date"))
        if key in seen_people:
            continue
        seen_people.add(key)
        deduped.append(person)
    people_doc["people"] = deduped


def _remember_new_people(item: dict, people_doc: dict) -> None:
    for author in item.get("_new_people") or []:
        people_doc["people"].append(
            {
                "name": author["name"],
                "college": author["college"],
                "department": author.get("department") or "College-level",
                "evidence_url": item["sources"][0]["url"],
                "date": item["_date"],
            }
        )


def _day_in_backfill(day: str) -> bool:
    return bool(day) and WINDOW_START <= day <= WINDOW_END and day < "2026-12-14"


def _commit_news_items(candidates: list[dict], docs: dict[Path, dict], seen: dict, people_doc: dict) -> dict:
    """Append news onto existing day files. Does not renumber ids or call write_days."""
    dirty: set[Path] = set()
    added = 0
    merged_count = 0
    added_by_month: dict[str, int] = {}
    merged_by_month: dict[str, int] = {}
    for item in candidates:
        day = item.get("_date") or ""
        if not _day_in_backfill(day):
            continue
        month = day[:7]
        match = _match_existing(item, docs, {"publication"}, fuzzy=True)
        if match is None:
            match = _match_existing(
                item, docs, {"news", "press-release", "appointment", "award"}, fuzzy=True, threshold=0.9
            )
        if match is not None:
            path, existing = match
            if _merge_story_into(existing, item):
                dirty.add(path)
            _remember_urls(item, seen, existing["id"])
            merged_count += 1
            merged_by_month[month] = merged_by_month.get(month, 0) + 1
            continue
        title_key = norm_title(item["headline"])
        if title_key and title_key in seen.get("titles", {}):
            continue
        path = DATA_ITEMS / day[:4] / f"{day}.json"
        document = docs.get(path)
        if document is None:
            document = {"date": day, "items": []}
            docs[path] = document
        item["id"] = _next_id(day, docs)
        document["items"].append(public_item(item))
        remember(item, seen)
        dirty.add(path)
        added += 1
        added_by_month[month] = added_by_month.get(month, 0) + 1
        _remember_new_people(item, people_doc)
    for path in sorted(dirty):
        save_json(path, docs[path])
    _dedupe_people(people_doc)
    return {
        "added": added,
        "merged": merged_count,
        "added_by_month": added_by_month,
        "merged_by_month": merged_by_month,
    }


def _commit_publications(items: list[dict], docs: dict[Path, dict], seen: dict, people_doc: dict) -> dict:
    """Append papers that are not already in the archive. Does not call write_days."""
    dirty: set[Path] = set()
    added = 0
    added_by_month: dict[str, int] = {}
    for item in items:
        day = item.get("_date") or ""
        if not _day_in_backfill(day):
            continue
        if already_seen(item, seen):
            continue
        path = DATA_ITEMS / day[:4] / f"{day}.json"
        document = docs.get(path)
        if document is None:
            document = {"date": day, "items": []}
            docs[path] = document
        item["id"] = _next_id(day, docs)
        document["items"].append(public_item(item))
        remember(item, seen)
        dirty.add(path)
        added += 1
        month = day[:7]
        added_by_month[month] = added_by_month.get(month, 0) + 1
        _remember_new_people(item, people_doc)
    for path in sorted(dirty):
        save_json(path, docs[path])
    _dedupe_people(people_doc)
    return {"added": added, "added_by_month": added_by_month}


def advance_last_item_date() -> None:
    state_path = ROOT / "data" / "state.json"
    state = load_json(state_path, {})
    latest = state.get("last_item_date") or ""
    if not isinstance(latest, str):
        latest = ""
    for path in DATA_ITEMS.glob("*/*.json"):
        if path.name.endswith(".sample.json"):
            continue
        day = path.stem
        if _day_in_backfill(day) and day > latest:
            latest = day
    if latest and latest != state.get("last_item_date"):
        state["last_item_date"] = latest
        save_json(state_path, state)


def _search_record(url: str) -> dict:
    return {
        "origin": "websearch",
        "kind": "news",
        "title": "",
        "date": None,
        "doi": "",
        "pmid": "",
        "journal": "",
        "issn": "",
        "authors": [],
        "pub_types": [],
        "amount": None,
        "award_id": "",
        "url": url,
        "source_name": urlparse(url).netloc,
        "needs_page": True,
    }


def _clean_search_url(url: str) -> str:
    parts = urlparse(url)
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    drop_query = host in {
        "freep.com",
        "mlive.com",
        "lansingstatejournal.com",
        "detroitnews.com",
        "bridgemi.com",
        "bridgedetroit.com",
        "crainsdetroit.com",
        "statnews.com",
        "wkar.org",
        "michiganpublic.org",
        "statenews.com",
        "wnem.com",
        "thecentersquare.com",
    }
    return parts._replace(query="" if drop_query else parts.query, fragment="").geturl()


def _load_search_urls(path: Path) -> tuple[list[str], list[str]]:
    urls: list[str] = []
    queries: list[str] = []
    seen_urls: set[str] = set()
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if line.lower().startswith("# query:"):
                queries.append(line.split(":", 1)[1].strip())
            continue
        url = line.split()[0]
        if not url.startswith("https://") or "web.archive.org" in url or url.lower().split("?")[0].endswith(".pdf"):
            continue
        url = _clean_search_url(url)
        if url in seen_urls:
            continue
        seen_urls.add(url)
        urls.append(url)
    return urls, queries


def _record_pass(progress: dict, key: str, months: list[str], payload_for) -> None:
    for month in months:
        record = progress["months"].setdefault(month, {"status": "done"})
        record[key] = payload_for(month)


def run_from_urls(path: Path) -> dict:
    """Open searched URLs and append the stories that check out. Does not rebuild papers."""
    print(f"=== search urls {path} ===", flush=True)
    reference = reference_data.load_reference()
    progress = ensure_progress()
    seen = load_json(BACKFILL / "seen.json", {})
    for key in ("dois", "pmids", "urls", "titles", "awards"):
        if not isinstance(seen.get(key), dict):
            seen[key] = {}
    people_doc = load_json(BACKFILL / "people-found-not-in-reference.json", {"people": []})
    notes: list[str] = []
    urls, queries = _load_search_urls(path)
    notes.append(f"Search URLs listed {len(urls)}")
    for query in queries:
        notes.append(f"Query: {query}")
    known = seen.get("urls", {})
    fresh = [url for url in urls if url not in known]
    notes.append(f"Search URLs already archived {len(urls) - len(fresh)}")
    records = [_search_record(url) for url in fresh]
    cache_month = path.stem[:-5] if path.stem.endswith("-urls") else path.stem
    try:
        records = confirm_pages(records, cache_month, notes, outside_cap=max(len(records), 1), campus_uncapped=True)
    except Exception as exc:
        notes.append(f"page confirm failed: {exc}")
        traceback.print_exc()
        records = []
    in_window = []
    for record in records:
        published = record.get("date")
        if record.get("kind") != "news" or not record.get("page_ok"):
            continue
        if isinstance(published, str) and fetchers.in_window(published) and _day_in_backfill(published):
            in_window.append(record)
    merged = merge_records(in_window)
    threshold = 25
    stats = {"dropped_low_score": 0, "dropped_not_in_scope": 0, "dropped_unverified": 0}
    candidates = []
    for record in merged:
        try:
            item = to_item(record, reference, threshold, stats)
        except Exception as exc:
            notes.append(f"score failed: {exc}")
            continue
        if item is None:
            continue
        if any(source["url"] in seen.get("urls", {}) for source in item["sources"]):
            continue
        if "published a story involving" in item["summary"]:
            stats["dropped_not_in_scope"] += 1
            continue
        candidates.append(item)
    candidates = verify_items(candidates, cache_month, notes)
    docs = _load_archive()
    result = _commit_news_items(candidates, docs, seen, people_doc)
    touched = sorted(set(result["added_by_month"]) | set(result["merged_by_month"]))
    years = re.findall(r"20\d\d", path.stem)
    year_months = [f"{year}-{index:02d}" for year in years for index in range(1, 13)]
    record_key = "search_pass" if path.stem == "search-2026-urls" else "search_pass_refill"

    def payload_for(month: str) -> dict:
        return {
            "finished": now_iso(),
            "candidates": len(fresh),
            "kept_new": result["added_by_month"].get(month, 0),
            "merged_into_existing": result["merged_by_month"].get(month, 0),
            "dropped_low_score": stats["dropped_low_score"],
            "dropped_not_in_scope": stats["dropped_not_in_scope"],
            "dropped_unverified": stats["dropped_unverified"],
            "notes": notes + ["Drop counts are for the whole search, not this month alone."],
        }

    _record_pass(progress, record_key, list(dict.fromkeys(year_months + touched)), payload_for)
    save_json(BACKFILL / "seen.json", seen)
    save_json(BACKFILL / "people-found-not-in-reference.json", people_doc)
    save_json(BACKFILL / "progress.json", progress)
    advance_last_item_date()
    print(f"  search added {result['added']} merged {result['merged']}", flush=True)
    return {"added": result["added"], "merged": result["merged"], "notes": notes}


def run_openalex_months(months: list[str], label: str) -> dict:
    """Append OpenAlex papers for these months until the free daily limit answers 429. Does not use --force."""
    print(f"=== openalex {label} ===", flush=True)
    reference = reference_data.load_reference()
    progress = ensure_progress()
    seen = load_json(BACKFILL / "seen.json", {})
    for key in ("dois", "pmids", "urls", "titles", "awards"):
        if not isinstance(seen.get(key), dict):
            seen[key] = {}
    people_doc = load_json(BACKFILL / "people-found-not-in-reference.json", {"people": []})
    institution = fetchers.openalex_institution(months[0])
    notes_by_month: dict[str, list[str]] = {}
    works_by_month: dict[str, int] = {}
    added_by_month: dict[str, int] = {}
    stopped = False
    stop_note = ""
    docs = _load_archive()
    for month in months:
        if stopped:
            notes_by_month[month] = [stop_note, "OpenAlex not started; daily limit already hit"]
            works_by_month[month] = 0
            continue
        found, notes = fetchers.fetch_openalex(month, institution, stop_on_429=True)
        notes_by_month[month] = notes
        works_by_month[month] = len(found)
        print(f"  {month}: {len(found)} works", flush=True)
        if any(note.startswith("OpenAlex stopped") for note in notes):
            stopped = True
            stop_note = next(note for note in notes if note.startswith("OpenAlex stopped"))
        threshold = int(progress["threshold_by_year"].get(month[:4], 25))
        stats = {"dropped_low_score": 0, "dropped_not_in_scope": 0, "dropped_unverified": 0}
        items = []
        for record in merge_records(found):
            published = record.get("date")
            if not isinstance(published, str) or published[:7] != month or not _day_in_backfill(published):
                continue
            try:
                item = to_item(record, reference, threshold, stats)
            except Exception as exc:
                notes.append(f"score failed: {exc}")
                continue
            if item is None or already_seen(item, seen):
                continue
            items.append(item)
        items = verify_items(items, month, notes)
        result = _commit_publications(items, docs, seen, people_doc)
        added_by_month[month] = result["added"]
        notes.append(f"OpenAlex kept {result['added']} dropped_low {stats['dropped_low_score']} out_of_scope {stats['dropped_not_in_scope']}")
        print(f"  {month}: kept {result['added']}", flush=True)

    def payload_for(month: str) -> dict:
        return {
            "finished": now_iso(),
            "works": works_by_month.get(month, 0),
            "kept_new": added_by_month.get(month, 0),
            "stopped": stopped,
            "notes": notes_by_month.get(month, []),
        }

    _record_pass(progress, "openalex_pass", months, payload_for)
    save_json(BACKFILL / "seen.json", seen)
    save_json(BACKFILL / "people-found-not-in-reference.json", people_doc)
    save_json(BACKFILL / "progress.json", progress)
    advance_last_item_date()
    kept = sum(added_by_month.values())
    print(f"  openalex added {kept} stopped {stopped}", flush=True)
    return {"added": kept, "stopped": stopped, "stop_note": stop_note}


def run_openalex_2026() -> dict:
    months = [f"2026-{index:02d}" for index in range(1, 13)]
    return run_openalex_months(months, "2026")


def run_openalex_gaps() -> dict:
    """Fill the 2024 and 2025 months that stopped on a rate limit. Leaves finished months alone."""
    months = [f"2024-{index:02d}" for index in range(6, 13)] + [f"2025-{index:02d}" for index in range(10, 13)]
    return run_openalex_months(months, "2024-2025 gaps")


def run_news_month(month: str) -> dict:
    """Append verified news. Does not rebuild papers or rewrite existing ids."""
    print(f"=== news {month} ===", flush=True)
    reference = reference_data.load_reference()
    progress = ensure_progress()
    seen = load_json(BACKFILL / "seen.json", {})
    for key in ("dois", "pmids", "urls", "titles", "awards"):
        if not isinstance(seen.get(key), dict):
            seen[key] = {}
    people_doc = load_json(BACKFILL / "people-found-not-in-reference.json", {"people": []})
    notes: list[str] = []
    records: list[dict] = []
    for label, job in (
        ("gdelt", lambda: fetchers.fetch_gdelt(month)),
        ("eurekalert", lambda: fetchers.fetch_eurekalert(month)),
    ):
        try:
            found, job_notes = job()
            notes.extend(job_notes)
            records.extend(found)
        except Exception as exc:
            notes.append(f"{label} failed: {exc}")
            traceback.print_exc()
    try:
        records.extend(discover_news(month, notes))
    except Exception as exc:
        notes.append(f"wayback failed: {exc}")
        traceback.print_exc()
    try:
        records = confirm_pages(records, month, notes, outside_cap=80, campus_uncapped=True)
    except Exception as exc:
        notes.append(f"page confirm failed: {exc}")
        traceback.print_exc()
        records = []
    in_window = []
    for record in records:
        published = record.get("date")
        if record.get("kind") != "news" or not record.get("page_ok"):
            continue
        if isinstance(published, str) and fetchers.in_window(published):
            in_window.append(record)
    merged = merge_records(in_window)
    threshold = int(progress["threshold_by_year"].get(month[:4], 25))
    stats = {"dropped_low_score": 0, "dropped_not_in_scope": 0, "dropped_unverified": 0}
    candidates = []
    for record in merged:
        try:
            item = to_item(record, reference, threshold, stats)
        except Exception as exc:
            notes.append(f"score failed: {exc}")
            continue
        if item is None:
            continue
        if any(source["url"] in seen.get("urls", {}) for source in item["sources"]):
            continue
        candidates.append(item)
    candidates = verify_items(candidates, month, notes)
    docs = _load_archive()
    result = _commit_news_items(candidates, docs, seen, people_doc)
    added = result["added"]
    merged_count = result["merged"]
    month_record = progress["months"].setdefault(month, {})
    month_record["news_pass"] = {
        "finished": now_iso(),
        "candidates": len(records),
        "kept_new": added,
        "merged_into_existing": merged_count,
        "dropped_low_score": stats["dropped_low_score"],
        "dropped_not_in_scope": stats["dropped_not_in_scope"],
        "dropped_unverified": stats["dropped_unverified"],
        "notes": notes,
    }
    save_json(BACKFILL / "seen.json", seen)
    save_json(BACKFILL / "people-found-not-in-reference.json", people_doc)
    save_json(BACKFILL / "progress.json", progress)
    print(f"  news added {added} merged {merged_count}", flush=True)
    return month_record["news_pass"]


def score_check() -> None:
    samples = [
        ("NEJM", "A randomized trial of treatment", None),
        ("JAMA Network Open", "Cohort study of blood pressure", None),
        ("The Lancet", "Global mortality estimates", None),
        ("Nature Communications", "A cell atlas", None),
        ("Scientific Reports", "A methods note", 3.0),
        ("PLOS ONE", "A survey", 3.0),
        ("Frontiers in Immunology", "Immune profiling", 6.0),
        ("Some Specialty Journal", "Observational cohort", 6.0),
        ("Blood", "A randomized trial of transplant", 12.0),
    ]
    for journal, title, cited in samples:
        tier, type_points, significance = scoring.publication_points(journal, title, cited)
        score, reason = scoring.score_parts(tier, type_points, [{"name": journal, "url": "https://doi.org/10.1000/example", "tier": tier}], significance)
        print(f"{score:3}  {journal}: {reason}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("month", nargs="?")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--news-only", action="store_true")
    parser.add_argument("--score-check", action="store_true")
    parser.add_argument("--from-urls", default="")
    parser.add_argument("--openalex-2026", action="store_true")
    parser.add_argument("--openalex-gaps", action="store_true")
    args = parser.parse_args()
    if args.score_check:
        score_check()
        return 0
    if args.force and (args.news_only or args.from_urls or args.openalex_2026 or args.openalex_gaps):
        parser.error("this pass appends items and does not rebuild papers")
    if args.from_urls:
        run_from_urls(Path(args.from_urls))
        return 0
    if args.openalex_2026:
        run_openalex_2026()
        return 0
    if args.openalex_gaps:
        run_openalex_gaps()
        return 0
    if not args.month:
        parser.error("give a month, for example 2024-01")
    if args.news_only:
        run_news_month(args.month)
        return 0
    run_month(args.month, force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
