#!/usr/bin/env python3
"""Build the static annual archive into site/ from the JSON files in data/."""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"
TEMPLATES = ROOT / "site-templates"

# Change this one value to control the robots meta tag on every generated page.
# "noindex, nofollow" asks search engines not to list the archive.
# "index, follow" allows listing. This is not access control: the Pages URL
# stays reachable by anyone who has it.
ROBOTS = "noindex, nofollow"

COLLEGES = ("Human Medicine", "Osteopathic Medicine", "Nursing")
TOP_STORY_LIMIT = 8
ITEM_FILE = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})\.json$")
YEAR_DIR = re.compile(r"^\d{4}$")

CATEGORIES = ["Henry Ford Health + MSU"]

TYPE_LABELS = {
    "publication": "Publication",
    "news": "News",
    "grant": "Grant",
    "award": "Award",
    "press-release": "Press release",
    "social": "Social",
    "conference": "Conference",
    "appointment": "Appointment",
    "risk": "Risk",
}

DEFAULT_TIERS = (
    {
        "tier": 1,
        "name": "Primary",
        "description": "College, university, or peer-reviewed source.",
    },
    {
        "tier": 2,
        "name": "Secondary",
        "description": "Established news outlet or professional organization.",
    },
    {
        "tier": 3,
        "name": "Tertiary",
        "description": "Social media, aggregator, or unverified mention.",
    },
)


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    print("Fix the data or run: python scripts/validate.py", file=sys.stderr)
    raise SystemExit(1)


def load_json(path: Path) -> object:
    if not path.is_file():
        fail(f"Missing {relative(path)}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        fail(f"{relative(path)}: line {exc.lineno}: {exc.msg}")
    raise AssertionError("unreachable")


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


DAILY_START = "2026-12-14"


def display_date(iso: str) -> str:
    parsed = datetime.strptime(iso, "%Y-%m-%d")
    return f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}"


def month_label(year_month: str) -> str:
    parsed = datetime.strptime(year_month, "%Y-%m")
    return f"{parsed.strftime('%B')} {parsed.year}"


def day_label(iso: str) -> str:
    parsed = datetime.strptime(iso, "%Y-%m-%d")
    return f"{parsed.strftime('%A')}, {parsed.strftime('%B')} {parsed.day}"


def needs_attention(item: dict) -> bool:
    return item.get("flag") == "risk" or item.get("type") == "risk"


def college_stat_id(name: str) -> str:
    return "stat-" + name.lower().replace(" ", "-")


def discover() -> tuple[list[int], list[dict], list[dict], list[str]]:
    items_root = DATA / "items"
    if not items_root.is_dir():
        fail("Missing data/items")

    years: list[int] = []
    items: list[dict] = []
    ignored: list[str] = []
    seen_ids: dict[str, str] = {}

    for year_dir in sorted(path for path in items_root.iterdir() if not path.name.startswith(".")):
        if not year_dir.is_dir() or YEAR_DIR.fullmatch(year_dir.name) is None:
            continue
        years.append(int(year_dir.name))
        for path in sorted(year_dir.iterdir()):
            if not path.is_file() or path.name.startswith("."):
                continue
            if path.name.endswith(".sample.json"):
                ignored.append(relative(path))
                continue
            if ITEM_FILE.fullmatch(path.name) is None:
                continue
            document = load_json(path)
            if not isinstance(document, dict):
                fail(f"{relative(path)}: expected an object")
            file_date = str(document.get("date") or path.name[:10])
            raw_items = document.get("items")
            if not isinstance(raw_items, list):
                fail(f"{relative(path)}: expected an items array")
            for item in raw_items:
                if not isinstance(item, dict) or "id" not in item:
                    fail(f"{relative(path)}: an item is missing id")
                item_id = str(item["id"])
                if item_id in seen_ids:
                    fail(f"Duplicate id {item_id!r} in {relative(path)} and {seen_ids[item_id]}")
                seen_ids[item_id] = relative(path)
                items.append({"date": file_date, **item})

    changes_doc = load_json(DATA / "roster-changes.json")
    if not isinstance(changes_doc, dict) or not isinstance(changes_doc.get("changes"), list):
        fail("data/roster-changes.json: expected a changes array")
    changes = [change for change in changes_doc["changes"] if isinstance(change, dict)]
    return years, items, changes, ignored


def tiers_for_legend() -> list[dict]:
    document = load_json(DATA / "source-tiers.json")
    entries = document.get("tiers") if isinstance(document, dict) else None
    if isinstance(entries, list) and entries:
        usable = [entry for entry in entries if isinstance(entry, dict) and "tier" in entry]
        return sorted(usable, key=lambda entry: entry["tier"])
    return list(DEFAULT_TIERS)


def fill(template: str, values: dict[str, str]) -> str:
    missing: list[str] = []

    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in values:
            missing.append(key)
            return match.group(0)
        return values[key]

    rendered = re.sub(r"@@([A-Z0-9_]+)@@", replace, template)
    if missing:
        raise SystemExit("Template tokens have no value: " + ", ".join(missing))
    return rendered


def render_sources(item: dict) -> str:
    sources = item.get("sources") or []
    if not isinstance(sources, list) or not sources:
        return ""
    label = "Merged sources" if len(sources) > 1 else "Source"
    rows = []
    for source in sources:
        if not isinstance(source, dict):
            continue
        rows.append(
            "<li>"
            f'<a class="source-link" href="{esc(source.get("url", ""))}">{esc(source.get("name", ""))}</a>'
            f'<span class="tier">Tier {esc(source.get("tier", ""))}</span>'
            "</li>"
        )
    return (
        '<div class="sources">'
        f'<p class="source-label">{label}</p>'
        f"<ol>{''.join(rows)}</ol>"
        "</div>"
    )


def render_people(item: dict) -> str:
    people = item.get("people") or []
    if not isinstance(people, list) or not people:
        return "No named person"
    names = "".join(f"<li>{esc(name)}</li>" for name in people)
    return f'<ul class="people">{names}</ul>'


def render_item(item: dict, heading: str, show_date: bool) -> str:
    if heading not in {"h3", "h5"}:
        raise ValueError(heading)
    risk_class = " is-risk" if needs_attention(item) else ""
    flag = '<p class="flag">Needs attention</p>' if needs_attention(item) else ""
    date_html = ""
    if show_date:
        date_html = (
            f'<p class="item-date"><a href="#day-{esc(item["date"])}">'
            f'<time datetime="{esc(item["date"])}">{esc(display_date(item["date"]))}</time>'
            "</a></p>"
        )
    type_label = TYPE_LABELS.get(str(item.get("type")), str(item.get("type", "")))
    confidence = str(item.get("confidence", "")).capitalize()
    categories = item.get("categories") or []
    category_html = ""
    if categories:
        category_html = (
            f'<div><dt>Category</dt><dd class="categories">{", ".join(esc(c) for c in categories)}</dd></div>'
        )
    return (
        f'<article class="item{risk_class}" data-id="{esc(item["id"])}">'
        f"{date_html}"
        f"<{heading}>{esc(item.get('headline', ''))}</{heading}>"
        f"{flag}"
        f'<p class="summary">{esc(item.get("summary", ""))}</p>'
        '<dl class="facts">'
        f"<div><dt>People</dt><dd>{render_people(item)}</dd></div>"
        f'<div><dt>Department</dt><dd>{esc(item.get("department", ""))}</dd></div>'
        f'<div><dt>College</dt><dd>{esc(item.get("college", ""))}</dd></div>'
        f"<div><dt>Type</dt><dd>{esc(type_label)}</dd></div>"
        f"{category_html}"
        "<div><dt>Score</dt><dd>"
        f'<span class="score">{esc(item.get("score", ""))}</span> '
        f'<span class="score-reason">{esc(item.get("score_reason", ""))}</span>'
        "</dd></div>"
        f"<div><dt>Confidence</dt><dd>{esc(confidence)}</dd></div>"
        "</dl>"
        f"{render_sources(item)}"
        "</article>"
    )


def render_change(change: dict, index: int) -> str:
    kind = "New hire" if change.get("change") == "hire" else "Departure"
    note = change.get("note") or ""
    note_html = f'<p class="note">{esc(note)}</p>' if str(note).strip() else ""
    return (
        f'<article class="change" data-change-index="{index}">'
        f"<h3>{esc(change.get('name', ''))} <span class=\"change-kind\">{kind}</span></h3>"
        "<p>"
        f'<time datetime="{esc(change.get("date", ""))}">{esc(display_date(str(change.get("date"))))}</time>'
        f" · {esc(change.get('college', ''))}"
        f" · {esc(change.get('department', ''))}"
        "</p>"
        f"<p>{esc(change.get('title', ''))}</p>"
        f"{note_html}"
        "</article>"
    )


def section_block(section_id: str, title: str, intro: str, body: str, empty_text: str, has_cards: bool) -> str:
    static_empty = "" if has_cards else f'<p class="empty">{esc(empty_text)}</p>'
    filter_empty = '<p class="filter-empty" hidden>Nothing matches these filters.</p>' if has_cards else ""
    return (
        f'<section id="{section_id}" aria-labelledby="{section_id}-heading">'
        f'<h2 id="{section_id}-heading">{esc(title)}</h2>'
        f'<p class="section-intro">{esc(intro)}</p>'
        f"{static_empty}{filter_empty}{body}"
        "</section>"
    )


def render_sections(items: list[dict], changes: list[dict]) -> str:
    ranked = sorted(items, key=lambda item: (-int(item["score"]), item["date"], str(item["headline"]).lower()))
    top = [item for item in ranked if int(item["score"]) > 0][:TOP_STORY_LIMIT]
    attention = sorted(
        (item for item in items if needs_attention(item)),
        key=lambda item: (item["date"], str(item["headline"]).lower()),
        reverse=True,
    )
    chronological = sorted(items, key=lambda item: (item["date"], str(item["headline"]).lower(), item["id"]))

    top_body = "".join(render_item(item, "h3", show_date=True) for item in top)
    attention_body = "".join(render_item(item, "h3", show_date=True) for item in attention)

    months: dict[str, dict[str, list[dict]]] = {}
    for item in chronological:
        months.setdefault(item["date"][:7], {}).setdefault(item["date"], []).append(item)

    month_links = []
    month_html = []
    for year_month, days in months.items():
        month_id = f"month-{year_month}"
        month_links.append(f'<li><a href="#{month_id}">{esc(month_label(year_month).split(" ")[0])}</a></li>')
        day_html = []
        for day, day_items in days.items():
            cards = "".join(render_item(item, "h5", show_date=False) for item in day_items)
            day_html.append(
                f'<div class="day" id="day-{esc(day)}">'
                f"<h4><time datetime=\"{esc(day)}\">{esc(day_label(day))}</time></h4>"
                f"{cards}</div>"
            )
        month_html.append(
            f'<section class="month" id="{month_id}">'
            f"<h3>{esc(month_label(year_month))}</h3>"
            f"{''.join(day_html)}</section>"
        )
    jump = ""
    if month_links:
        jump = '<nav class="month-jump" aria-label="Months"><ul>' + "".join(month_links) + "</ul></nav>"
    timeline_body = jump + "".join(month_html)
    change_body = "".join(render_change(change, index) for index, change in enumerate(changes))

    return "".join(
        (
            section_block(
                "top-stories",
                "Top stories of the year",
                "Highest scores first. A later date wins a tie. Stories scored zero stay in the timeline only.",
                top_body,
                "No scored stories yet.",
                bool(top),
            ),
            section_block(
                "needs-attention",
                "Needs attention",
                "Items flagged risk, or filed with type risk. Newest first.",
                attention_body,
                "Nothing needs attention.",
                bool(attention),
            ),
            section_block(
                "timeline",
                "Timeline",
                "January through December, for reading the year in order and for the PDF.",
                timeline_body,
                "No items for this year yet.",
                bool(chronological),
            ),
            section_block(
                "roster-changes",
                "Roster changes",
                "New hires and departures recorded for this year.",
                change_body,
                "No hires or departures recorded for this year.",
                bool(changes),
            ),
        )
    )


def render_summary(items: list[dict], changes: list[dict]) -> str:
    counts = {college: 0 for college in COLLEGES}
    for item in items:
        college = str(item.get("college"))
        if college in counts:
            counts[college] += 1
    attention = sum(1 for item in items if needs_attention(item))
    hires = sum(1 for change in changes if change.get("change") == "hire")
    departures = sum(1 for change in changes if change.get("change") == "departure")
    cells = [
        ("stat-total", len(items), "Items"),
        ("stat-attention", attention, "Need attention"),
        ("stat-hires", hires, "New hires"),
        ("stat-departures", departures, "Departures"),
    ]
    for college in COLLEGES:
        cells.append((college_stat_id(college), counts[college], college))
    html_cells = "".join(
        f'<li><span class="stat-value" id="{stat_id}">{count}</span><span class="stat-label">{esc(label)}</span></li>'
        for stat_id, count, label in cells
    )
    return f'<ul class="stats">{html_cells}</ul>'


def option_list(pairs: list[tuple[str, str]]) -> str:
    return "".join(f'<option value="{esc(value)}">{esc(label)}</option>' for value, label in pairs)


def year_nav(years: list[int], active: int, prefix: str) -> str:
    items = []
    for year in sorted(years, reverse=True):
        current = ' aria-current="page"' if year == active else ""
        items.append(f'<li><a href="{prefix}{year}/index.html"{current}>{year}</a></li>')
    return "".join(items)


def footer(year: int, generated: str) -> str:
    if "noindex" in ROBOTS:
        search_note = "This page sends a noindex tag so search engines are asked not to list it."
    else:
        search_note = "This page allows search engines to index it."
    tier_items = "".join(
        f"<li><strong>Tier {esc(entry['tier'])}, {esc(entry['name'])}.</strong> {esc(entry['description'])}</li>"
        for entry in tiers_for_legend()
    )
    return (
        f"<p>MSU Healthcare PR archive for {year}. Generated <time datetime=\"{esc(generated)}\">{esc(generated)}</time>. "
        "The bot commits JSON under data/. GitHub Actions builds this site.</p>"
        f"<p>{search_note} Noindex is not access control. Anyone with the address can open the page.</p>"
        f"<h2>Source tiers</h2><ul>{tier_items}</ul>"
    )


def embed(payload: dict) -> str:
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def render_page(
    template: str,
    year: int,
    years: list[int],
    items: list[dict],
    changes: list[dict],
    home: bool,
    today: str,
    generated: str,
) -> str:
    prefix = "" if home else "../"
    content_dates = [item["date"] for item in items]
    content_dates.extend(str(change["date"]) for change in changes if change.get("date"))
    updated = max(content_dates) if content_dates else today
    closed = ""
    utc_year = int(today[:4])
    if year < utc_year:
        closed = '<p class="banner">Closed year. This is the final archive page for the year.</p>'
    elif year > utc_year:
        closed = '<p class="banner">This year is open. Items appear after the bot commits them.</p>'
    started = display_date(DAILY_START)
    accuracy = (
        f'<p class="accuracy">Daily runs started <time datetime="{esc(DAILY_START)}">{esc(started)}</time>. '
        "The record is more accurate from that date on.</p>"
    )

    date_values = sorted(content_dates)
    min_attr = f' min="{esc(date_values[0])}"' if date_values else ""
    max_attr = f' max="{esc(date_values[-1])}"' if date_values else ""
    departments = sorted({str(item.get("department")) for item in items if item.get("department")})
    departments.extend(str(change.get("department")) for change in changes if change.get("department"))
    departments = sorted(set(departments), key=str.lower)
    payload = {"year": year, "items": items, "roster_changes": changes}

    return fill(
        template,
        {
            "ROBOTS": esc(ROBOTS),
            "TITLE": esc(f"{year} archive · MSU Healthcare PR"),
            "ASSET_PREFIX": prefix,
            "YEAR": str(year),
            "UPDATED_ISO": esc(updated),
            "UPDATED_DISPLAY": esc(display_date(updated)),
            "CLOSED_NOTE": closed,
            "ACCURACY_NOTE": accuracy,
            "YEAR_NAV": year_nav(years, year, prefix),
            "SUMMARY": render_summary(items, changes),
            "COLLEGE_OPTIONS": option_list([(college, college) for college in COLLEGES]),
            "DEPARTMENT_OPTIONS": option_list([(name, name) for name in departments]),
            "CATEGORY_OPTIONS": option_list([(name, name) for name in CATEGORIES]),
            "TYPE_OPTIONS": option_list([(key, TYPE_LABELS[key]) for key in TYPE_LABELS]),
            "DATE_MIN_ATTR": min_attr,
            "DATE_MAX_ATTR": max_attr,
            "SECTIONS": render_sections(items, changes),
            "JSON_HREF": f"{prefix}data/{year}.json",
            "FOOTER": footer(year, generated),
            "EMBEDDED_JSON": embed(payload),
        },
    )


def write_year_json(year: int, items: list[dict], changes: list[dict], generated: str) -> None:
    payload = {
        "year": year,
        "generated": generated,
        "items": items,
        "roster_changes": changes,
    }
    destination = SITE / "data" / f"{year}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def reset_site() -> None:
    if SITE.is_symlink():
        raise SystemExit("site/ is a symlink. Refusing to replace it.")
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    shutil.copytree(TEMPLATES / "assets", SITE / "assets")


def main() -> int:
    template_path = TEMPLATES / "page.html"
    if not template_path.is_file():
        print(f"Missing {relative(template_path)}", file=sys.stderr)
        return 1

    years, items, changes, ignored = discover()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not years:
        years = [int(today[:4])]
    home_year = int(today[:4]) if int(today[:4]) in years else max(years)
    template = template_path.read_text(encoding="utf-8")
    reset_site()

    for year in years:
        year_items = [item for item in items if str(item["date"]).startswith(f"{year}-")]
        year_changes = [change for change in changes if str(change.get("date", "")).startswith(f"{year}-")]
        year_items = sorted(year_items, key=lambda item: (item["date"], str(item["headline"]).lower(), item["id"]))
        year_changes = sorted(year_changes, key=lambda change: (str(change.get("date")), str(change.get("name", "")).lower()))
        page = render_page(template, year, years, year_items, year_changes, False, today, generated)
        destination = SITE / str(year) / "index.html"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(page, encoding="utf-8", newline="\n")
        write_year_json(year, year_items, year_changes, generated)
        print(f"Wrote {relative(destination)}")
        if year == home_year:
            home = render_page(template, year, years, year_items, year_changes, True, today, generated)
            (SITE / "index.html").write_text(home, encoding="utf-8", newline="\n")
            print("Wrote site/index.html")

    if ignored:
        print("Ignored by the build (sample files):")
        for path in ignored:
            print(f"  {path}")
    print("Years in the selector: " + ", ".join(str(year) for year in sorted(years, reverse=True)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
