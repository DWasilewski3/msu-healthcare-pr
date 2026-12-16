"""Pull candidate records for one month. Every response is cached."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from calendar import monthrange
from datetime import date, timedelta
from urllib.parse import quote, urlencode

import http_cache

EMAIL = "h0ravpjf@mail.grokbot.com"
WINDOW_START = date(2024, 1, 1)
WINDOW_END = date(2026, 12, 13)
MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def month_bounds(month: str) -> tuple[date, date]:
    year, mon = (int(part) for part in month.split("-"))
    start = date(year, mon, 1)
    end = date(year, mon, monthrange(year, mon)[1])
    if end > WINDOW_END:
        end = WINDOW_END
    if start < WINDOW_START:
        start = WINDOW_START
    return start, end


def in_window(value: str) -> bool:
    try:
        day = date.fromisoformat(value)
    except ValueError:
        return False
    return WINDOW_START <= day <= WINDOW_END


def _text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return re.sub(r"\s+", " ", "".join(node.itertext())).strip()


def _parse_parts(year: str, month: str, day: str) -> str | None:
    if not year.isdigit():
        return None
    mon = MONTHS.get(month[:3].lower(), 0) if month and not month.isdigit() else int(month or "0")
    if mon < 1 or mon > 12:
        return None
    raw_day = int(day) if day.isdigit() else 1
    try:
        return date(int(year), mon, min(raw_day, monthrange(int(year), mon)[1])).isoformat()
    except ValueError:
        return None


def _pubmed_date(article: ET.Element) -> str | None:
    dates = []
    for node in article.findall("./Article/ArticleDate"):
        parsed = _parse_parts(_text(node.find("Year")), _text(node.find("Month")), _text(node.find("Day")))
        if parsed:
            dates.append(parsed)
    pub = article.find("./Article/Journal/JournalIssue/PubDate")
    if pub is not None:
        parsed = _parse_parts(_text(pub.find("Year")), _text(pub.find("Month")), _text(pub.find("Day")))
        if parsed:
            dates.append(parsed)
        else:
            medline = _text(pub.find("MedlineDate"))
            match = re.search(r"(20\d{2})\s+([A-Za-z]{3})", medline)
            if match:
                parsed = _parse_parts(match.group(1), match.group(2), "1")
                if parsed:
                    dates.append(parsed)
    history = article.find("./PubmedData/History")
    if history is not None:
        for node in history.findall("PubMedPubDate"):
            parsed = _parse_parts(_text(node.find("Year")), _text(node.find("Month")), _text(node.find("Day")))
            if parsed:
                dates.append(parsed)
    return min(dates) if dates else None


def pubmed_pmids(term: str, month: str, label: str) -> tuple[list[str], str]:
    ids: list[str] = []
    retstart = 0
    total = None
    note = ""
    while True:
        params = urlencode(
            {
                "db": "pubmed",
                "retmode": "json",
                "retmax": "10000",
                "retstart": str(retstart),
                "term": term,
                "tool": "msu-healthpr-backfill",
                "email": EMAIL,
            }
        )
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + params
        status, payload = http_cache.get_json(url, month, f"v1-pubmed-esearch-{label}-{retstart}")
        if status != 200 or not isinstance(payload, dict):
            note = f"PubMed esearch {label} status {status}"
            break
        result = payload.get("esearchresult") or {}
        if total is None:
            try:
                total = int(result.get("count") or 0)
            except (TypeError, ValueError):
                total = 0
        batch = [str(pmid) for pmid in result.get("idlist") or []]
        ids.extend(batch)
        retstart += len(batch)
        if not batch or retstart >= (total or 0) or retstart > 20000:
            break
    return ids, note


def pubmed_fetch(pmids: list[str], month: str) -> list[dict]:
    records = []
    for start in range(0, len(pmids), 150):
        batch = pmids[start : start + 150]
        params = urlencode(
            {
                "db": "pubmed",
                "retmode": "xml",
                "id": ",".join(batch),
                "tool": "msu-healthpr-backfill",
                "email": EMAIL,
            }
        )
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + params
        status, body = http_cache.get_bytes(url, month, f"v1-pubmed-efetch-{start}")
        if status != 200 or not body:
            continue
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            continue
        for article in root.findall("PubmedArticle"):
            record = _pubmed_article(article)
            if record:
                records.append(record)
    return records


def _pubmed_article(article: ET.Element) -> dict | None:
    title = _text(article.find("./MedlineCitation/Article/ArticleTitle"))
    if not title:
        return None
    pmid = _text(article.find("./MedlineCitation/PMID"))
    journal = _text(article.find("./MedlineCitation/Article/Journal/Title"))
    issn = _text(article.find("./MedlineCitation/Article/Journal/ISSN"))
    doi = ""
    for node in article.findall("./PubmedData/ArticleIdList/ArticleId"):
        if (node.get("IdType") or "").lower() == "doi":
            doi = _text(node).lower()
    if not doi:
        for node in article.findall("./MedlineCitation/Article/ELocationID"):
            if (node.get("EIdType") or "").lower() == "doi":
                doi = _text(node).lower()
    authors = []
    for author in article.findall("./MedlineCitation/Article/AuthorList/Author"):
        if _text(author.find("CollectiveName")):
            continue
        fore = _text(author.find("ForeName")) or _text(author.find("Initials"))
        last = _text(author.find("LastName"))
        name = (fore + " " + last).strip()
        affiliations = [_text(node) for node in author.findall("./AffiliationInfo/Affiliation")]
        affiliations = [item for item in affiliations if item]
        if name:
            authors.append(
                {
                    "name": name,
                    "affiliations": affiliations,
                    "corresponding": False,
                }
            )
    pub_types = [_text(node).lower() for node in article.findall("./MedlineCitation/Article/PublicationTypeList/PublicationType")]
    published = _pubmed_date(article)
    url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else ""
    if doi:
        url = "https://doi.org/" + doi
    return {
        "origin": "pubmed",
        "kind": "publication",
        "title": title,
        "date": published,
        "doi": doi,
        "pmid": pmid,
        "journal": journal,
        "issn": issn,
        "authors": authors,
        "pub_types": pub_types,
        "amount": None,
        "award_id": "",
        "url": url,
        "source_name": journal or "PubMed",
    }


def fetch_pubmed(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    dp = f'("{start.strftime("%Y/%m/%d")}"[dp] : "{end.strftime("%Y/%m/%d")}"[dp])'
    queries = {
        "msu": f'"Michigan State"[Affiliation] AND {dp}',
        "chm": f'"College of Human Medicine"[Affiliation] AND {dp}',
        "com": f'"College of Osteopathic Medicine"[Affiliation] AND "Michigan State"[Affiliation] AND {dp}',
        "nursing": f'("College of Nursing"[Affiliation] OR "School of Nursing"[Affiliation]) AND "Michigan State"[Affiliation] AND {dp}',
        "hfh": f'"Henry Ford"[Affiliation] AND "Michigan State"[Affiliation] AND {dp}',
        "risk": (
            '("Retracted Publication"[pt] OR "Retraction of Publication"[pt] OR '
            '"Expression of Concern"[pt] OR "Published Erratum"[pt]) AND '
            f'"Michigan State"[Affiliation] AND {dp}'
        ),
    }
    notes = []
    pmids: list[str] = []
    seen = set()
    for label, term in queries.items():
        found, note = pubmed_pmids(term, month, label)
        if note:
            notes.append(note)
        for pmid in found:
            if pmid not in seen:
                seen.add(pmid)
                pmids.append(pmid)
        notes.append(f"PubMed {label} pmids {len(found)}")
    records = pubmed_fetch(pmids, month)
    notes.append(f"PubMed articles parsed {len(records)}")
    return records, notes


def openalex_institution(month: str) -> str:
    url = "https://api.openalex.org/institutions?search=" + quote("Michigan State University") + f"&mailto={EMAIL}"
    status, payload = http_cache.get_json(url, "shared", "v1-openalex-institution")
    if status != 200 or not isinstance(payload, dict):
        return "I87216513"
    for result in payload.get("results") or []:
        name = ((result.get("display_name") or "")).lower()
        if name == "michigan state university":
            openalex_id = result.get("id") or ""
            return openalex_id.rstrip("/").split("/")[-1]
    return "I87216513"


def fetch_openalex(month: str, institution: str, stop_on_429: bool = False) -> tuple[list[dict], list[str]]:
    """One request per day. A combined date-range filter drops the institution filter."""
    start, end = month_bounds(month)
    records = []
    notes = []
    day = start
    while day <= end:
        filt = f"authorships.institutions.lineage:{institution},publication_date:{day.isoformat()}"
        page = 1
        while page <= 5:
            url = (
                "https://api.openalex.org/works?filter="
                + filt
                + "&per-page=200&page="
                + str(page)
                + f"&mailto={EMAIL}&select=id,doi,title,publication_date,authorships,primary_location,type,ids"
            )
            status, payload = http_cache.get_json(url, month, f"v2-openalex-{day.isoformat()}-p{page}")
            if status != 200 or not isinstance(payload, dict):
                notes.append(f"OpenAlex {day.isoformat()} status {status}")
                if stop_on_429 and status == 429:
                    notes.append(f"OpenAlex stopped at {day.isoformat()} status 429")
                    notes.append(f"OpenAlex works {len(records)} institution {institution}")
                    return records, notes
                break
            results = payload.get("results") or []
            for work in results:
                record = _openalex_work(work)
                if record:
                    records.append(record)
            if len(results) < 200:
                break
            page += 1
        day += timedelta(days=1)
    notes.append(f"OpenAlex works {len(records)} institution {institution}")
    return records, notes


def _openalex_work(work: dict) -> dict | None:
    title = work.get("title") or ""
    if not isinstance(title, str) or not title.strip():
        return None
    doi = (work.get("doi") or "")
    if isinstance(doi, str) and doi.startswith("https://doi.org/"):
        doi = doi[len("https://doi.org/") :]
    doi = doi.lower()
    authors = []
    for authorship in work.get("authorships") or []:
        author = authorship.get("author") or {}
        name = author.get("display_name") or ""
        affiliations = list(authorship.get("raw_affiliation_strings") or [])
        if name:
            authors.append(
                {
                    "name": name,
                    "affiliations": [item for item in affiliations if isinstance(item, str)],
                    "corresponding": bool(authorship.get("is_corresponding")),
                }
            )
    location = work.get("primary_location") or {}
    source = location.get("source") or {}
    journal = source.get("display_name") or ""
    issn_list = source.get("issn") or []
    issn = issn_list[0] if isinstance(issn_list, list) and issn_list else ""
    published = work.get("publication_date") or ""
    if not isinstance(published, str) or len(published) != 10:
        published = None
    url = "https://doi.org/" + doi if doi else (work.get("id") or "")
    if isinstance(url, str) and url.startswith("http://"):
        url = "https://" + url[len("http://") :]
    return {
        "origin": "openalex",
        "kind": "preprint" if work.get("type") == "preprint" else "publication",
        "title": title.strip(),
        "date": published,
        "doi": doi,
        "pmid": "",
        "journal": journal,
        "issn": issn or "",
        "authors": authors,
        "pub_types": ["preprint"] if work.get("type") == "preprint" else [],
        "amount": None,
        "award_id": "",
        "url": url if isinstance(url, str) and url.startswith("https://") else "",
        "source_name": journal or "OpenAlex",
    }


def fetch_europepmc(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    query = f'AFF:"Michigan State" AND FIRST_PDATE:[{start.isoformat()} TO {end.isoformat()}]'
    records = []
    notes = []
    cursor = "*"
    pages = 0
    while cursor and pages < 10:
        pages += 1
        params = urlencode(
            {
                "query": query,
                "format": "json",
                "resultType": "core",
                "pageSize": "1000",
                "cursorMark": cursor,
            }
        )
        url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + params
        status, payload = http_cache.get_json(url, month, f"v1-epmc-{pages}")
        if status != 200 or not isinstance(payload, dict):
            notes.append(f"Europe PMC status {status}")
            break
        result_list = (payload.get("resultList") or {}).get("result") or []
        for result in result_list:
            record = _epmc_result(result)
            if record:
                records.append(record)
        next_cursor = payload.get("nextCursorMark") or ""
        if not result_list or next_cursor == cursor:
            break
        cursor = next_cursor
    notes.append(f"Europe PMC records {len(records)}")
    return records, notes


def _epmc_result(result: dict) -> dict | None:
    title = result.get("title") or ""
    if not isinstance(title, str) or not title.strip():
        return None
    doi = (result.get("doi") or "")
    doi = doi.lower() if isinstance(doi, str) else ""
    authors = []
    author_list = ((result.get("authorList") or {}).get("author")) or []
    if isinstance(author_list, dict):
        author_list = [author_list]
    for author in author_list:
        if not isinstance(author, dict):
            continue
        name = author.get("fullName") or ""
        if not name and author.get("lastName"):
            name = ((author.get("firstName") or "") + " " + author.get("lastName")).strip()
        affiliation = author.get("affiliation") or ""
        if isinstance(name, str) and name.strip():
            authors.append(
                {
                    "name": name.strip(),
                    "affiliations": [affiliation] if isinstance(affiliation, str) and affiliation else [],
                    "corresponding": False,
                }
            )
    published = result.get("firstPublicationDate") or ""
    if not isinstance(published, str) or len(published) < 10:
        published = None
    else:
        published = published[:10]
    journal = result.get("journalTitle") or ""
    pmid = str(result.get("pmid") or "")
    url = "https://doi.org/" + doi if doi else (f"https://europepmc.org/article/MED/{pmid}" if pmid else "")
    return {
        "origin": "europepmc",
        "kind": "preprint" if (result.get("pubType") or "") == "preprint" else "publication",
        "title": re.sub(r"\s+", " ", title).strip(),
        "date": published,
        "doi": doi,
        "pmid": pmid,
        "journal": journal if isinstance(journal, str) else "",
        "issn": result.get("journalIssn") or "",
        "authors": authors,
        "pub_types": [],
        "amount": None,
        "award_id": "",
        "url": url,
        "source_name": journal or "Europe PMC",
    }


def fetch_reporter(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    records = []
    notes = []
    for label, field in (("notice", "award_notice_date"), ("start", "project_start_date")):
        offset = 0
        while offset < 2000:
            body = {
                "criteria": {
                    "org_names": ["MICHIGAN STATE UNIVERSITY"],
                    field: {"from_date": start.isoformat(), "to_date": end.isoformat()},
                },
                "offset": offset,
                "limit": 500,
                "sort_field": "award_notice_date",
                "sort_order": "asc",
            }
            status, payload = http_cache.get_json(
                "https://api.reporter.nih.gov/v2/projects/search",
                month,
                f"v1-reporter-{label}-{offset}",
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )
            if status != 200 or not isinstance(payload, dict):
                notes.append(f"NIH RePORTER {label} status {status}")
                break
            results = payload.get("results") or []
            for project in results:
                record = _reporter_project(project, month, field)
                if record:
                    records.append(record)
            if len(results) < 500:
                break
            offset += 500
    notes.append(f"NIH RePORTER records {len(records)}")
    return records, notes


def _date_only(value: object) -> str | None:
    if not isinstance(value, str) or len(value) < 10:
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return None


def _reporter_project(project: dict, month: str, which: str) -> dict | None:
    title = project.get("project_title") or ""
    if not isinstance(title, str) or not title.strip():
        return None
    notice = _date_only(project.get("award_notice_date"))
    started = _date_only(project.get("project_start_date"))
    if which == "award_notice_date":
        published = notice
    else:
        published = started if started and started[:7] == month else None
        if notice and notice[:7] == month:
            return None
    if not published or published[:7] != month:
        return None
    amount = project.get("award_amount")
    try:
        amount = int(amount) if amount is not None else None
    except (TypeError, ValueError):
        amount = None
    award_type = str(project.get("award_type") or "")
    is_new = bool(project.get("is_new"))
    if award_type not in {"1", "2"} and not is_new and not (amount is not None and amount >= 1_000_000):
        return None
    authors = []
    org = project.get("organization") or {}
    org_dept = org.get("org_dept") if isinstance(org.get("org_dept"), str) else ""
    dept_type = org.get("dept_type") if isinstance(org.get("dept_type"), str) else ""
    dept = ", ".join(part for part in (org_dept, dept_type, "Michigan State University") if part)
    for pi in project.get("principal_investigators") or []:
        if not isinstance(pi, dict):
            continue
        name = pi.get("full_name") or ""
        if isinstance(name, str) and "," in name:
            last, first = [part.strip() for part in name.split(",", 1)]
            name = (first.split()[0] + " " + last).strip() if first else last
        if isinstance(name, str) and name.strip():
            authors.append(
                {
                    "name": name.strip(),
                    "affiliations": [f"{dept}, Michigan State University".strip(", ")],
                    "corresponding": bool(pi.get("is_contact_pi")),
                }
            )
    appl = project.get("appl_id")
    project_num = str(project.get("project_num") or appl or "")
    url = f"https://reporter.nih.gov/project-details/{appl}" if appl else ""
    return {
        "origin": "reporter",
        "kind": "grant",
        "title": re.sub(r"\s+", " ", title).strip(),
        "date": published,
        "doi": "",
        "pmid": "",
        "journal": "",
        "issn": "",
        "authors": authors,
        "pub_types": [],
        "amount": amount,
        "award_id": project_num,
        "award_type": award_type,
        "dept_type": org.get("dept_type") or "",
        "url": url,
        "source_name": "NIH RePORTER",
    }


def fetch_biorxiv(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    records = []
    notes = []
    for server in ("medrxiv", "biorxiv"):
        cursor = 0
        while cursor < 5000:
            url = f"https://api.biorxiv.org/details/{server}/{start.isoformat()}/{end.isoformat()}/{cursor}"
            status, payload = http_cache.get_json(url, month, f"v1-{server}-{cursor}")
            if status != 200 or not isinstance(payload, dict):
                notes.append(f"{server} status {status}")
                break
            collection = payload.get("collection") or []
            if not collection:
                break
            for paper in collection:
                record = _preprint(paper, server)
                if record:
                    records.append(record)
            cursor += len(collection)
            messages = payload.get("messages") or []
            total = 0
            if messages and isinstance(messages[0], dict):
                try:
                    total = int(messages[0].get("total") or 0)
                except (TypeError, ValueError):
                    total = 0
            if cursor >= total:
                break
    notes.append(f"bioRxiv/medRxiv records {len(records)}")
    return records, notes


def _preprint(paper: dict, server: str) -> dict | None:
    institution = paper.get("author_corresponding_institution") or ""
    authors_raw = paper.get("authors") or ""
    blob = f"{institution} {authors_raw}"
    if "michigan state" not in blob.lower() and "college of human medicine" not in blob.lower():
        return None
    title = paper.get("title") or ""
    if not isinstance(title, str) or not title.strip():
        return None
    doi = (paper.get("doi") or "").lower()
    published = paper.get("date") or ""
    if not isinstance(published, str) or len(published) < 10:
        return None
    authors = []
    corresponding = paper.get("author_corresponding") or ""
    for piece in str(authors_raw).split(";"):
        name = piece.strip()
        if not name:
            continue
        if "," in name:
            last, first = [part.strip() for part in name.split(",", 1)]
            name = (first + " " + last).strip()
        authors.append(
            {
                "name": name,
                "affiliations": [institution] if institution and name == corresponding else [],
                "corresponding": name == corresponding,
            }
        )
    if corresponding and not any(author["corresponding"] for author in authors):
        authors.insert(0, {"name": corresponding, "affiliations": [institution] if institution else [], "corresponding": True})
    url = "https://doi.org/" + doi if doi else ""
    return {
        "origin": server,
        "kind": "preprint",
        "title": title.strip(),
        "date": published[:10],
        "doi": doi,
        "pmid": "",
        "journal": server,
        "issn": "",
        "authors": authors,
        "pub_types": ["preprint"],
        "amount": None,
        "award_id": "",
        "url": url,
        "source_name": "medRxiv" if server == "medrxiv" else "bioRxiv",
    }


def fetch_crossref_risk(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    records = []
    notes = []
    for update_type in ("retraction", "correction"):
        params = urlencode(
            {
                "filter": f"update-type:{update_type},from-update-date:{start.isoformat()},until-update-date:{end.isoformat()}",
                "query.affiliation": "Michigan State University",
                "rows": "200",
                "mailto": EMAIL,
            }
        )
        url = "https://api.crossref.org/works?" + params
        status, payload = http_cache.get_json(url, month, f"v1-crossref-{update_type}")
        if status != 200 or not isinstance(payload, dict):
            notes.append(f"Crossref {update_type} status {status}")
            continue
        items = ((payload.get("message") or {}).get("items")) or []
        for item in items:
            blob = json.dumps(item.get("author") or []) + " " + json.dumps(item.get("institution") or [])
            affiliations = json.dumps(item).lower()
            if "michigan state" not in affiliations and "college of human medicine" not in affiliations:
                continue
            title_list = item.get("title") or []
            title = title_list[0] if title_list else ""
            if not title:
                continue
            doi = (item.get("DOI") or "").lower()
            published = None
            updated = item.get("update-to") or []
            # The work's issued date is a poor proxy; prefer the filter window's records
            # and the created/deposited date when it falls in this month.
            for field in ("published", "created", "deposited", "issued"):
                parts = ((item.get(field) or {}).get("date-parts") or [[]])[0]
                if len(parts) >= 3:
                    try:
                        published = date(int(parts[0]), int(parts[1]), int(parts[2])).isoformat()
                    except (TypeError, ValueError):
                        published = None
                if published and published[:7] == month:
                    break
                published = None
            if published is None:
                continue
            risk_kind = "retraction" if update_type == "retraction" or "retraction" in blob.lower() else "correction"
            records.append(
                {
                    "origin": "crossref",
                    "kind": "risk",
                    "risk_kind": risk_kind,
                    "title": title,
                    "date": published,
                    "doi": doi,
                    "pmid": "",
                    "journal": ((item.get("container-title") or [""])[0]),
                    "issn": "",
                    "authors": [],
                    "pub_types": [risk_kind],
                    "amount": None,
                    "award_id": "",
                    "url": "https://doi.org/" + doi if doi else "",
                    "source_name": ((item.get("container-title") or ["Crossref"])[0]),
                }
            )
    notes.append(f"Crossref risk records {len(records)}")
    return records, notes


def fetch_nsf(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    params = urlencode(
        {
            "awardeeName": "Michigan State University",
            "dateStart": start.strftime("%m/%d/%Y"),
            "dateEnd": end.strftime("%m/%d/%Y"),
            "offset": "1",
            "rpp": "25",
        }
    )
    url = "https://api.nsf.gov/services/v1/awards.json?" + params
    status, payload = http_cache.get_json(url, month, "v1-nsf")
    notes = []
    if status != 200 or not isinstance(payload, dict):
        # Research.gov is the older endpoint and still answers some clients.
        url = "https://www.research.gov/awardapi-service/v1/awards.json?" + params
        status, payload = http_cache.get_json(url, month, "v1-nsf-researchgov")
    if status != 200 or not isinstance(payload, dict):
        return [], [f"NSF status {status}"]
    awards = ((payload.get("response") or {}).get("award")) or payload.get("award") or []
    if isinstance(awards, dict):
        awards = [awards]
    records = []
    for award in awards:
        if not isinstance(award, dict):
            continue
        title = award.get("title") or ""
        if not title:
            continue
        pi_first = award.get("piFirstName") or ""
        pi_last = award.get("piLastName") or ""
        name = (str(pi_first) + " " + str(pi_last)).strip()
        amount = award.get("fundsObligatedAmt") or award.get("estimatedTotalAmt") or award.get("fundsObligated")
        try:
            amount = int(float(amount))
        except (TypeError, ValueError):
            amount = None
        published = award.get("date") or award.get("startDate") or ""
        if isinstance(published, str) and "/" in published:
            parts = published.split("/")
            if len(parts) == 3:
                published = f"{parts[2]}-{parts[0].zfill(2)}-{parts[1].zfill(2)}"
        if not isinstance(published, str) or len(published) < 10 or published[:7] != month:
            continue
        award_id = str(award.get("id") or award.get("awd_id") or "")
        records.append(
            {
                "origin": "nsf",
                "kind": "grant",
                "title": str(title).strip(),
                "date": published[:10],
                "doi": "",
                "pmid": "",
                "journal": "",
                "issn": "",
                "authors": [{"name": name, "affiliations": ["Michigan State University"], "corresponding": True}] if name else [],
                "pub_types": [],
                "amount": amount,
                "award_id": "NSF-" + award_id if award_id else "",
                "url": f"https://www.nsf.gov/awardsearch/showAward?AWD_ID={award_id}" if award_id else "",
                "source_name": "NSF Award Search",
            }
        )
    notes.append(f"NSF records {len(records)}")
    return records, notes


def fetch_usaspending(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    body = {
        "filters": {
            "time_period": [{"start_date": start.isoformat(), "end_date": end.isoformat()}],
            "recipient_search_text": ["Michigan State University"],
            "award_type_codes": ["02", "03", "04", "05"],
        },
        "fields": [
            "Award ID",
            "Recipient Name",
            "Award Amount",
            "Description",
            "Start Date",
            "Awarding Agency",
            "generated_internal_id",
        ],
        "limit": 100,
        "page": 1,
        "sort": "Award Amount",
        "order": "desc",
    }
    status, payload = http_cache.get_json(
        "https://api.usaspending.gov/api/v2/search/spending_by_award/",
        month,
        "v1-usaspending",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    if status != 200 or not isinstance(payload, dict):
        return [], [f"USAspending status {status}"]
    records = []
    for award in payload.get("results") or []:
        if not isinstance(award, dict):
            continue
        title = award.get("Description") or ""
        if not isinstance(title, str) or not title.strip():
            continue
        published = award.get("Start Date") or ""
        if not isinstance(published, str) or len(published) < 10:
            continue
        amount = award.get("Award Amount")
        try:
            amount = int(float(amount))
        except (TypeError, ValueError):
            amount = None
        internal = award.get("generated_internal_id") or ""
        url = f"https://www.usaspending.gov/award/{internal}" if internal else ""
        records.append(
            {
                "origin": "usaspending",
                "kind": "grant",
                "title": title.strip(),
                "date": published[:10],
                "doi": "",
                "pmid": "",
                "journal": "",
                "issn": "",
                "authors": [],
                "pub_types": [],
                "amount": amount,
                "award_id": str(award.get("Award ID") or ""),
                "url": url if isinstance(url, str) and url.startswith("https://") else "",
                "source_name": "USAspending",
                "agency": award.get("Awarding Agency") or "",
            }
        )
    return records, [f"USAspending records {len(records)}"]


def fetch_gdelt(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    start_stamp = start.strftime("%Y%m%d") + "000000"
    end_stamp = end.strftime("%Y%m%d") + "235959"
    phrases = [
        '"College of Human Medicine" "Michigan State"',
        '"College of Osteopathic Medicine" "Michigan State"',
        '"College of Nursing" "Michigan State"',
        '"Henry Ford" "Michigan State" (medicine OR nursing OR health)',
        '"MSU College of Human Medicine"',
    ]
    records = []
    notes = []
    seen_urls = set()
    for index, phrase in enumerate(phrases):
        params = urlencode(
            {
                "query": phrase,
                "mode": "artlist",
                "format": "json",
                "startdatetime": start_stamp,
                "enddatetime": end_stamp,
                "maxrecords": "75",
                "sourcelang": "english",
            }
        )
        url = "https://api.gdeltproject.org/api/v2/doc/doc?" + params
        status, payload = http_cache.get_json(url, month, f"v1-gdelt-{index}")
        if status != 200 or not isinstance(payload, dict):
            notes.append(f"GDELT query {index} status {status}")
            continue
        articles = payload.get("articles") or []
        for article in articles:
            link = article.get("url") or ""
            title = article.get("title") or ""
            if not isinstance(link, str) or not link.startswith("https://"):
                continue
            if link in seen_urls:
                continue
            seen_urls.add(link)
            seendate = str(article.get("seendate") or "")
            published = None
            if len(seendate) >= 8 and seendate[:8].isdigit():
                published = f"{seendate[:4]}-{seendate[4:6]}-{seendate[6:8]}"
            records.append(
                {
                    "origin": "gdelt",
                    "kind": "news",
                    "title": title if isinstance(title, str) else "",
                    "date": published,
                    "doi": "",
                    "pmid": "",
                    "journal": "",
                    "issn": "",
                    "authors": [],
                    "pub_types": [],
                    "amount": None,
                    "award_id": "",
                    "url": link,
                    "source_name": article.get("domain") or "News",
                    "needs_page": True,
                }
            )
    notes.append(f"GDELT candidates {len(records)}")
    return records, notes


def _eurekalert_links(raw: str) -> set[str]:
    links = set(re.findall(r"https://www\.eurekalert\.org/news-releases/\d+", raw, flags=re.I))
    links.update(
        "https://www.eurekalert.org" + path
        for path in re.findall(r'href="(/news-releases/\d+)"', raw, flags=re.I)
    )
    return links


def fetch_eurekalert(month: str) -> tuple[list[dict], list[str]]:
    """Quoted institution search. Release dates are read later from each page."""
    queries = [
        '"Michigan State University"',
        '"College of Human Medicine"',
        '"College of Osteopathic Medicine" AND "Michigan State"',
        '"College of Nursing" AND "Michigan State"',
    ]
    records = []
    notes = []
    seen_urls: set[str] = set()
    for index, query in enumerate(queries):
        data = urlencode(
            {
                "single_line_search[keywords]": query,
                "single_line_search[search]": "Search",
            }
        ).encode()
        status, body = http_cache.get_bytes(
            "https://www.eurekalert.org/simplesearch",
            "shared",
            f"v1-eurekalert-{index}",
            data=data,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Referer": "https://www.eurekalert.org/news-releases/browse",
            },
        )
        if status != 200 or not body:
            notes.append(f"EurekAlert query {index} status {status}")
            continue
        pages = [body]
        raw = body.decode("utf-8", errors="replace")
        if "incapsula" in raw.lower() or "_incapsula_resource" in raw.lower():
            notes.append(f"EurekAlert query {index} blocked")
            continue
        extra_paths = []
        for path in re.findall(r'href="(/advancedSearch/\d+(?:/\d+){2,4})"', raw):
            if path not in extra_paths:
                extra_paths.append(path)
        for page_index, path in enumerate(extra_paths[:12]):
            page_status, page_body = http_cache.get_bytes(
                "https://www.eurekalert.org" + path,
                "shared",
                f"v1-eurekalert-{index}-p{page_index}",
            )
            if page_status == 200 and page_body:
                pages.append(page_body)
        added = 0
        blocked = False
        for page in pages:
            text = page.decode("utf-8", errors="replace")
            if "incapsula" in text.lower():
                blocked = True
                continue
            for link in sorted(_eurekalert_links(text)):
                if link in seen_urls:
                    continue
                seen_urls.add(link)
                added += 1
                records.append(
                    {
                        "origin": "eurekalert",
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
                        "url": link,
                        "source_name": "EurekAlert",
                        "needs_page": True,
                    }
                )
        if blocked:
            notes.append(f"EurekAlert query {index} blocked")
        notes.append(f"EurekAlert query {index} links {added}")
    notes.append(f"EurekAlert candidates {len(records)}")
    return records, notes


def fetch_courtlistener(month: str) -> tuple[list[dict], list[str]]:
    start, end = month_bounds(month)
    params = urlencode(
        {
            "q": '"Michigan State" "College of Human Medicine"',
            "type": "o",
            "filed_after": start.isoformat(),
            "filed_before": end.isoformat(),
        }
    )
    url = "https://www.courtlistener.com/api/rest/v4/search/?" + params
    status, payload = http_cache.get_json(url, month, "v1-courtlistener")
    if status in {401, 403}:
        return [], [f"CourtListener status {status} (no token; public search blocked)"]
    if status != 200 or not isinstance(payload, dict):
        return [], [f"CourtListener status {status}"]
    return [], [f"CourtListener results {payload.get('count', 0)}"]
