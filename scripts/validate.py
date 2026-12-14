#!/usr/bin/env python3
"""Validate every archive data file against the JSON Schemas in schemas/."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SCHEMAS = ROOT / "schemas"

ITEM_FILE = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})(?:\.sample)?\.json$")
YEAR_DIR = re.compile(r"^\d{4}$")
DATE_TEXT = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REQUIRED_FILES = (
    "roster.json",
    "roster-changes.json",
    "source-tiers.json",
    "state.json",
)


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


class DuplicateKeyError(ValueError):
    pass


def reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    obj: dict = {}
    for key, value in pairs:
        if key in obj:
            raise DuplicateKeyError(f"duplicate key {key!r}")
        obj[key] = value
    return obj


def load_json(path: Path) -> tuple[object | None, str | None]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeError:
        return None, f"{relative(path)}: file is not valid UTF-8"
    except OSError as exc:
        return None, f"{relative(path)}: {exc}"
    try:
        return json.loads(text, object_pairs_hook=reject_duplicate_keys), None
    except DuplicateKeyError as exc:
        return None, f"{relative(path)}: {exc}"
    except json.JSONDecodeError as exc:
        return None, f"{relative(path)}: line {exc.lineno}: {exc.msg}"


def pointer(error: object) -> str:
    path = "$"
    for piece in error.absolute_path:  # type: ignore[attr-defined]
        if isinstance(piece, int):
            path += f"[{piece}]"
        else:
            path += f".{piece}"
    return path


def collect_schema_errors(validator: object, instance: object, label: str) -> list[str]:
    messages = []
    errors = sorted(
        validator.iter_errors(instance),  # type: ignore[attr-defined]
        key=lambda error: list(error.absolute_path),
    )
    for error in errors:
        messages.append(f"{label}: {pointer(error)}: {error.message}")
    return messages


def parse_calendar_date(value: object, label: str) -> str | None:
    if not isinstance(value, str) or DATE_TEXT.fullmatch(value) is None:
        return f"{label}: expected a YYYY-MM-DD date"
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return f"{label}: {value} is not a real calendar date"
    return None


def real_date(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
        from jsonschema.exceptions import SchemaError
    except ImportError:
        print("jsonschema is not installed. From the repo root, run:", file=sys.stderr)
        print("  python -m pip install -r requirements.txt", file=sys.stderr)
        return 1

    errors: list[str] = []
    item_schema, schema_error = load_json(SCHEMAS / "item.schema.json")
    roster_schema, roster_error = load_json(SCHEMAS / "roster.schema.json")
    if schema_error:
        errors.append(schema_error)
    if roster_error:
        errors.append(roster_error)
    if errors:
        return finish(errors)

    defs = roster_schema.get("$defs", {}) if isinstance(roster_schema, dict) else {}
    companion = {}
    for name in ("changeLog", "sourceTiers", "botState"):
        if not isinstance(defs, dict) or name not in defs:
            errors.append(f"schemas/roster.schema.json: missing $defs.{name}")
        else:
            companion[name] = defs[name]
    if errors:
        return finish(errors)

    validators = {}
    for label, schema in (
        ("schemas/item.schema.json", item_schema),
        ("schemas/roster.schema.json", roster_schema),
        ("schemas/roster.schema.json#changeLog", companion["changeLog"]),
        ("schemas/roster.schema.json#sourceTiers", companion["sourceTiers"]),
        ("schemas/roster.schema.json#botState", companion["botState"]),
    ):
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as exc:
            errors.append(f"{label}: invalid schema: {exc.message}")
            continue
        validators[label] = Draft202012Validator(schema)
    if errors:
        return finish(errors)

    for name in REQUIRED_FILES:
        path = DATA / name
        if not path.is_file():
            errors.append(f"data/{name}: missing required file")

    roster_path = DATA / "roster.json"
    changes_path = DATA / "roster-changes.json"
    tiers_path = DATA / "source-tiers.json"
    state_path = DATA / "state.json"

    roster = load_document(roster_path, errors)
    changes = load_document(changes_path, errors)
    tiers = load_document(tiers_path, errors)
    state = load_document(state_path, errors)

    if roster is not None:
        errors.extend(
            collect_schema_errors(validators["schemas/roster.schema.json"], roster, relative(roster_path))
        )
        check_roster_dates(roster, relative(roster_path), errors)
    if changes is not None:
        errors.extend(
            collect_schema_errors(
                validators["schemas/roster.schema.json#changeLog"],
                changes,
                relative(changes_path),
            )
        )
    if tiers is not None:
        errors.extend(
            collect_schema_errors(
                validators["schemas/roster.schema.json#sourceTiers"],
                tiers,
                relative(tiers_path),
            )
        )
        check_tier_numbers(tiers, relative(tiers_path), errors)
    if state is not None:
        errors.extend(
            collect_schema_errors(
                validators["schemas/roster.schema.json#botState"],
                state,
                relative(state_path),
            )
        )
        check_state_date(state, relative(state_path), errors)

    item_validator = validators["schemas/item.schema.json"]
    published_ids: dict[str, str] = {}
    sample_count = 0
    published_count = 0
    years_on_disk: set[str] = set()

    items_root = DATA / "items"
    if not items_root.is_dir():
        errors.append("data/items: missing directory")
    else:
        for year_dir in sorted(path for path in items_root.iterdir() if not path.name.startswith(".")):
            if not year_dir.is_dir() or YEAR_DIR.fullmatch(year_dir.name) is None:
                errors.append(f"{relative(year_dir)}: expected a four-digit year directory")
                continue
            years_on_disk.add(year_dir.name)
            for path in sorted(year_dir.iterdir()):
                if path.name == ".gitkeep" or path.name.startswith("."):
                    continue
                if path.is_dir():
                    errors.append(f"{relative(path)}: unexpected directory")
                    continue
                match = ITEM_FILE.fullmatch(path.name)
                if match is None:
                    errors.append(
                        f"{relative(path)}: file name must be YYYY-MM-DD.json "
                        "or YYYY-MM-DD.sample.json"
                    )
                    continue
                file_date = match.group("date")
                is_sample = path.name.endswith(".sample.json")
                label = relative(path)
                if file_date[:4] != year_dir.name:
                    errors.append(f"{label}: date {file_date} is not in year folder {year_dir.name}")
                if not real_date(file_date):
                    errors.append(f"{label}: {file_date} is not a real calendar date")
                document = load_document(path, errors)
                if document is None:
                    continue
                errors.extend(collect_schema_errors(item_validator, document, label))
                if not isinstance(document, dict):
                    continue
                if document.get("date") != file_date:
                    errors.append(
                        f"{label}: date is {document.get('date')!r} but the file name says {file_date}"
                    )
                seen_in_file: set[str] = set()
                raw_items = document.get("items")
                if not isinstance(raw_items, list):
                    raw_items = []
                for index, item in enumerate(raw_items):
                    if not isinstance(item, dict):
                        continue
                    item_id = item.get("id")
                    if not isinstance(item_id, str):
                        continue
                    if item_id in seen_in_file:
                        errors.append(f"{label}: $.items[{index}].id: duplicate id {item_id!r} in this file")
                    seen_in_file.add(item_id)
                    if is_sample:
                        continue
                    previous = published_ids.get(item_id)
                    if previous:
                        errors.append(
                            f"{label}: $.items[{index}].id: id {item_id!r} is also used in {previous}"
                        )
                    else:
                        published_ids[item_id] = label
                if is_sample:
                    sample_count += 1
                else:
                    published_count += 1

    if isinstance(changes, dict):
        for index, change in enumerate(changes.get("changes") or []):
            if not isinstance(change, dict):
                continue
            date_value = change.get("date")
            label = f"{relative(changes_path)}: $.changes[{index}].date"
            if isinstance(date_value, str) and DATE_TEXT.fullmatch(date_value):
                problem = parse_calendar_date(date_value, label)
                if problem:
                    errors.append(problem)
                elif date_value[:4] not in years_on_disk:
                    errors.append(
                        f"{label}: {date_value} has no data/items/{date_value[:4]}/ directory, "
                        "so the site would not show this change"
                    )

    if errors:
        return finish(errors)

    checked = 4 + published_count + sample_count
    sample_note = ""
    if sample_count:
        sample_note = (
            f" {sample_count} sample file{'s' if sample_count != 1 else ''} "
            "matched the schema and will be ignored by scripts/build_site.py."
        )
    print(f"Validated {checked} data files.{sample_note}")
    return 0


def load_document(path: Path, errors: list[str]) -> object | None:
    if not path.is_file():
        return None
    document, problem = load_json(path)
    if problem:
        errors.append(problem)
        return None
    return document


def check_roster_dates(roster: object, label: str, errors: list[str]) -> None:
    if not isinstance(roster, dict):
        return
    as_of = roster.get("as_of")
    if isinstance(as_of, str):
        problem = parse_calendar_date(as_of, f"{label}: $.as_of")
        if problem:
            errors.append(problem)


def check_state_date(state: object, label: str, errors: list[str]) -> None:
    if not isinstance(state, dict):
        return
    last_item_date = state.get("last_item_date")
    if isinstance(last_item_date, str):
        problem = parse_calendar_date(last_item_date, f"{label}: $.last_item_date")
        if problem:
            errors.append(problem)


def check_tier_numbers(tiers: object, label: str, errors: list[str]) -> None:
    if not isinstance(tiers, dict) or not isinstance(tiers.get("tiers"), list):
        return
    seen: dict[int, int] = {}
    for index, entry in enumerate(tiers["tiers"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("tier"), int):
            continue
        tier = entry["tier"]
        if tier in seen:
            errors.append(
                f"{label}: $.tiers[{index}].tier: tier {tier} is also defined at $.tiers[{seen[tier]}]"
            )
        else:
            seen[tier] = index


def finish(errors: list[str]) -> int:
    for message in errors:
        print(message, file=sys.stderr)
    noun = "error" if len(errors) == 1 else "errors"
    print(f"Validation failed with {len(errors)} {noun}.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
