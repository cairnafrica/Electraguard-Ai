#!/usr/bin/env python3
"""Write one review sheet (CSV) per language for native-speaker reviewers.

Each row pairs the English source with the current translation, so a reviewer can mark it
correct or write a better version. Rows are ordered by how much harm a bad translation does:
public pages and phone messages first, then observer screens. Staff screens are left out
because staff work in English.

    python3 scripts/language-review-sheets.py [output_dir]
"""

import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MESSAGES = ROOT / "frontend" / "messages"
LANGUAGES = {"pcm": "Nigerian Pidgin", "ha": "Hausa", "yo": "Yoruba", "ig": "Igbo"}

# Message groups by screen id prefix (see docs/design/screens). First match wins.
PRIORITIES = (
    ("1 public", ("c0", "p0", "pub", "results", "common", "sys")),
    ("2 observer", ("o0", "o1", "o2", "ob", "incident", "notice", "ui")),
)
COLUMNS = ("priority", "screen", "key", "english", "current", "correct (yes/no)", "better wording", "note")


def flatten(tree, prefix=""):
    for key, value in tree.items():
        if key.startswith("_"):
            continue
        if isinstance(value, dict):
            yield from flatten(value, f"{prefix}{key}.")
        else:
            yield f"{prefix}{key}", value


def priority(key):
    group = key.split(".", 1)[0]
    for label, prefixes in PRIORITIES:
        if group.startswith(prefixes):
            return label
    return None


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def phone_rows(language):
    """SMS and USSD text lives in the backend, not in the website messages."""
    text = load_module(ROOT / "backend" / "phone_channels" / "text.py")
    for name in ("MENUS", "LABELS", "KEYWORDS"):
        table = getattr(text, name)
        for index, (english, current) in enumerate(zip(table["en"], table[language])):
            yield "0 phone", "sms-ussd", f"{name.lower()}.{index}", english, current
    for name in ("LANGUAGE_REPLY", "CHECK_MATCHED_REPLY", "CHECK_QUEUED_REPLY", "CHECK_SAFETY_REPLY"):
        table = getattr(text, name)
        yield "0 phone", "sms-ussd", name.lower(), table["en"], table[language]


def website_rows(language):
    english = dict(flatten(json.loads((MESSAGES / "en.json").read_text(encoding="utf-8"))))
    current = dict(flatten(json.loads((MESSAGES / f"{language}.json").read_text(encoding="utf-8"))))
    for key, source in english.items():
        label = priority(key)
        if label:
            yield label, key.split(".", 1)[0], key, source, current.get(key, "")


def write_sheet(language, output_dir):
    rows = sorted([*phone_rows(language), *website_rows(language)], key=lambda row: row[0])
    path = output_dir / f"{language}-{LANGUAGES[language].lower().replace(' ', '-')}.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as sheet:
        writer = csv.writer(sheet)
        writer.writerow(COLUMNS)
        writer.writerows(row + ("", "", "") for row in rows)
    return path, len(rows)


def main():
    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "field-kits" / "language-review"
    output_dir.mkdir(parents=True, exist_ok=True)
    for language in LANGUAGES:
        path, count = write_sheet(language, output_dir)
        print(f"{path.relative_to(ROOT)}: {count} rows")


if __name__ == "__main__":
    main()
