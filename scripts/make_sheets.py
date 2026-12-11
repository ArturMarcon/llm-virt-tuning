#!/usr/bin/env python3
"""Create blank grading sheets for the blinded responses (Sections 4.5-4.6).

grading/rubric_scores.csv  one row per (response, applicable rubric item):
    hash, prompt, item, score (0/1), quote (verbatim text justifying the score), note
grading/directives.csv     one row per configuration directive found in a response:
    hash, prompt, directive, kind (flag/xml/sysctl/command/...),
    status (valid/invalid/outdated), reference (manual or validator used), note

Graders fill in the sheets using only data/blind/*.md, which carry no model name.
Rows already present are kept, so the script can be re-run after new collections.

Usage: python3 scripts/make_sheets.py
"""
import csv
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCORE_COLS = ["hash", "prompt", "item", "score", "quote", "note"]
DIR_COLS = ["hash", "prompt", "directive", "kind", "status", "reference", "note"]


def existing(path, key):
    if not path.exists():
        return [], set()
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    return rows, {key(r) for r in rows}


def main():
    rubric = json.loads((ROOT / "rubric/rubric.json").read_text())["items"]
    blind = sorted((ROOT / "data/blind").glob("*.md"))
    if not blind:
        raise SystemExit("No responses in data/blind/. Run scripts/collect.py first.")
    out = ROOT / "grading"
    out.mkdir(exist_ok=True)

    scores_path = out / "rubric_scores.csv"
    rows, seen = existing(scores_path, lambda r: (r["hash"], r["item"]))
    for f in blind:
        h = f.stem
        pid = re.search(r"\((P\d)\)", f.read_text(encoding="utf-8").splitlines()[0]).group(1)
        for item, spec in rubric.items():
            if pid in spec["prompts"] and (h, item) not in seen:
                rows.append({"hash": h, "prompt": pid, "item": item, "score": "", "quote": "", "note": ""})
    rows.sort(key=lambda r: (r["hash"], r["item"]))
    with scores_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, SCORE_COLS)
        w.writeheader()
        w.writerows(rows)

    dir_path = out / "directives.csv"
    if not dir_path.exists():
        with dir_path.open("w", newline="", encoding="utf-8") as fh:
            csv.DictWriter(fh, DIR_COLS).writeheader()

    print(f"{len(blind)} responses; {len(rows)} rubric rows in {scores_path.relative_to(ROOT)}")
    print(f"Add one row per configuration directive to {dir_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
