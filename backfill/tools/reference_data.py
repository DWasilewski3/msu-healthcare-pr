"""Name, college, and department matching against data/researchers.json."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_PATH = ROOT / "data" / "researchers.json"

COLLEGES = ("Human Medicine", "Osteopathic Medicine", "Nursing")
COLLEGE_FULL = {
    "Human Medicine": "College of Human Medicine",
    "Osteopathic Medicine": "College of Osteopathic Medicine",
    "Nursing": "College of Nursing",
}

CREDENTIALS = {
    "md", "do", "phd", "ph", "d", "rn", "mph", "ms", "msn", "dnp", "msw", "facs",
    "faan", "faanp", "mba", "msc", "bsn", "drph", "pharmd", "dds", "dvm", "edd",
    "jr", "sr", "ii", "iii", "iv", "v",
}

# Non-health departments landed in the reference because one person has a joint
# appointment. Matching them from affiliation text would pull in the rest of MSU.
NON_HEALTH_DEPTS = {
    "animal sciences",
    "anthropology",
    "biosystems and agricultural engineering",
    "chemical engineering and materials science",
    "chemistry",
    "civil and environmental engineering",
    "communication",
    "communication arts and sciences",
    "communications",
    "computational mathematics, science and engineering",
    "computer science and engineering",
    "counseling, educational psychology and special education (cepse)",
    "criminal justice",
    "earth and environmental sciences",
    "electrical and computer engineering",
    "large animal sciences",
    "mechanical engineering",
    "media and information",
    "philosophy",
    "physics and astronomy",
    "plant biology",
    "plant, soil, and microbial sciences",
    "advertising and public relations",
}


def norm_space(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def norm_name(value: str) -> str:
    text = (value or "").lower().replace(".", " ")
    text = text.replace("’", "'")
    text = re.sub(r"[^a-z\s\-']", " ", text)
    tokens = []
    for token in text.split():
        if token in CREDENTIALS:
            continue
        tokens.append(token)
    return " ".join(tokens)


def name_key(value: str) -> tuple[str, str] | None:
    tokens = [token for token in norm_name(value).split() if token not in {"dr"}]
    if len(tokens) < 2:
        return None
    return tokens[0], tokens[-1]


def load_reference() -> dict:
    document = json.loads(REFERENCE_PATH.read_text(encoding="utf-8-sig"))
    departments = []
    for entry in document["categories"]["departments_and_units"]:
        name = entry["name"]
        departments.append(
            {
                "name": name,
                "colleges": [college for college in entry.get("colleges", []) if college in COLLEGES],
                "is_unit": bool(entry.get("is_unit")),
                "people_count": int(entry.get("people_count") or 0),
            }
        )
    departments.sort(key=lambda item: len(item["name"]), reverse=True)

    by_full: dict[str, list] = {}
    by_pair: dict[tuple[str, str], list] = {}
    people = []
    for person in document["people"]:
        college = person.get("college")
        if college not in COLLEGES:
            continue
        record = {
            "name": person.get("name") or "",
            "college": college,
            "department": person.get("primary_department") or "College-level",
            "henry_ford": person.get("henry_ford"),
            "keywords": [str(word).lower() for word in person.get("research_keywords") or []],
        }
        full = norm_name(record["name"])
        pair = name_key(record["name"])
        if not full or pair is None:
            continue
        record["full"] = full
        record["pair"] = pair
        people.append(record)
        by_full.setdefault(full, []).append(record)
        by_pair.setdefault(pair, []).append(record)

    units = []
    for unit in document.get("units") or []:
        news = unit.get("news_url")
        if isinstance(news, str) and news.startswith("https://"):
            units.append({"name": unit.get("name") or "", "news_url": news})

    return {
        "departments": departments,
        "by_full": by_full,
        "by_pair": by_pair,
        "people": people,
        "units": units,
    }


def mentions_msu(text: str) -> bool:
    lowered = text.lower()
    if "michigan state university" in lowered or "michigan state univ" in lowered:
        return True
    if "college of human medicine" in lowered:
        return True
    if re.search(r"\bmsu\b", lowered) and ("east lansing" in lowered or "college" in lowered or "medicine" in lowered or "nursing" in lowered):
        return True
    return False


def henry_ford_mentioned(text: str) -> bool:
    lowered = text.lower()
    return "henry ford" in lowered


def natural_science_only(text: str) -> bool:
    lowered = text.lower()
    if "natural science" not in lowered:
        return False
    return not colleges_in(text)


def colleges_in(text: str) -> list[str]:
    lowered = text.lower()
    found: list[str] = []
    msu = "michigan state" in lowered or "east lansing" in lowered or re.search(r"\bmsu\b", lowered) is not None
    if "college of human medicine" in lowered or "human medicine" in lowered and msu:
        found.append("Human Medicine")
    if "college of osteopathic medicine" in lowered or ("osteopathic medicine" in lowered and msu):
        found.append("Osteopathic Medicine")
    if msu and ("college of nursing" in lowered or "school of nursing" in lowered or re.search(r"\bmsu nursing\b", lowered)):
        found.append("Nursing")
    return found


def _phrase_in(phrase: str, text: str) -> bool:
    pattern = r"(?<![a-z])" + re.escape(phrase.lower()) + r"(?![a-z])"
    return re.search(pattern, text.lower()) is not None


def department_in(text: str, reference: dict, college_hint: str | None = None) -> dict | None:
    """Longest health-unit department named in this affiliation."""
    lowered = text.lower()
    stripped = lowered
    for phrase in (
        "college of human medicine",
        "college of osteopathic medicine",
        "college of nursing",
        "school of nursing",
        "michigan state university",
    ):
        stripped = stripped.replace(phrase, " ")
    best = None
    for department in reference["departments"]:
        name = department["name"]
        key = name.lower()
        if key in NON_HEALTH_DEPTS:
            continue
        if not department["is_unit"] and (department["people_count"] < 8 or len(name) < 15):
            continue
        if not department["colleges"]:
            continue
        if key == "pediatrics" and college_hint is None:
            continue
        if key in {"medicine", "surgery", "nursing", "pediatrics", "radiology", "psychiatry", "neurology", "physiology"}:
            if not _phrase_in(f"department of {key}", text) and not _phrase_in(f"division of {key}", text):
                continue
        elif not _phrase_in(key, stripped):
            continue
        if college_hint and college_hint not in department["colleges"]:
            # Keep looking for a same-named unit in the named college.
            continue
        best = department
        break
    if best is None and college_hint == "Human Medicine" and _phrase_in("pediatrics", text):
        for department in reference["departments"]:
            if department["name"] == "Pediatrics and Human Development":
                return department
    return best


def lookup_person(name: str, reference: dict) -> list[dict]:
    full = norm_name(name)
    exact = reference["by_full"].get(full)
    if exact:
        return exact
    pair = name_key(name)
    if pair is None:
        return []
    return reference["by_pair"].get(pair, [])


def classify_author(name: str, affiliations: list[str], reference: dict) -> dict | None:
    """Return a health-college author, or None when this author does not count."""
    blob = " ".join(affiliations)
    if not blob.strip():
        blob = ""
    msu = mentions_msu(blob) or any(mentions_msu(part) for part in affiliations)
    college_hits = colleges_in(blob)
    if not msu and not college_hits:
        return None
    if natural_science_only(blob) and not college_hits:
        return None

    people = lookup_person(name, reference)
    unique = people[0] if len(people) == 1 else None
    department = department_in(blob, reference, college_hits[0] if len(college_hits) == 1 else None)
    if department is None and len(college_hits) == 1:
        department = department_in(blob, reference, college_hits[0])

    college = None
    department_name = None
    confidence = "low"
    evidence = "affiliation"

    if len(college_hits) == 1:
        college = college_hits[0]
        confidence = "high"
    elif len(college_hits) > 1:
        college = college_hits[0]
        confidence = "medium"

    if department is not None:
        department_name = department["name"]
        if college is None and len(department["colleges"]) == 1:
            college = department["colleges"][0]
            confidence = "medium" if confidence == "low" else confidence
        elif college is None and unique and unique["college"] in department["colleges"]:
            college = unique["college"]
            confidence = "medium"

    person_supported = False
    if unique is not None and msu:
        dept_named = unique["department"].lower() in blob.lower() if unique["department"] else False
        college_named = COLLEGE_FULL[unique["college"]].lower() in blob.lower() or unique["college"].lower() in blob.lower()
        if dept_named or college_named or college == unique["college"]:
            person_supported = True
            if college is None:
                college = unique["college"]
            if department_name is None:
                department_name = unique["department"]
            if confidence == "low":
                confidence = "medium"
        elif college is None and department is None:
            # Unique roster match plus a bare Michigan State affiliation.
            college = unique["college"]
            department_name = unique["department"]
            confidence = "low"
            evidence = "name-plus-msu"

    if college is None:
        return None
    if confidence == "low" and evidence == "name-plus-msu":
        # Caller keeps these only when the item is otherwise important.
        pass
    elif department is None and not college_hits and not person_supported:
        return None

    if unique and unique["henry_ford"] == "hfh-employee":
        own_msu = mentions_msu(blob) or bool(college_hits)
        if not own_msu:
            return None

    display = unique["name"] if unique and person_supported else norm_space(name)
    if not display:
        return None
    return {
        "name": display,
        "college": college,
        "department": department_name or "College-level",
        "confidence": confidence,
        "henry_ford": unique["henry_ford"] if unique else None,
        "in_reference": unique is not None and (person_supported or confidence != "low"),
        "matched_reference": unique is not None,
        "evidence": evidence,
        "affiliations": affiliations,
    }
