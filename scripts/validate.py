#!/usr/bin/env python3
"""Check every entry. Exit code 1 and a readable list of problems if anything is wrong.

    python scripts/validate.py            # the whole repository
    python scripts/validate.py --root DIR # another checkout (used by the tests)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from common import COLLECTIONS, ROOT, entry_path, figure, norm_title, read_yaml


def _valid_date(text: str) -> bool:
    try:
        dt.date.fromisoformat(text)
        return True
    except ValueError:
        return False


def check(root: Path) -> list[str]:
    problems: list[str] = []
    tax = read_yaml(root / "data" / "taxonomy.yaml")
    tags = {v["id"] for f in tax["tags"] for v in f["values"]}
    langs = {s["id"] for s in tax["sign_languages"]}
    sources = {s["id"] for s in read_yaml(root / "data" / "sources.yaml")}
    if len(tags) != sum(len(f["values"]) for f in tax["tags"]):
        problems.append("data/taxonomy.yaml: a tag id is used twice")

    fields, names = {f["id"] for f in tax["venue_fields"]}, [m for v in tax["venues"] for m in v["match"]]
    problems += [f"data/taxonomy.yaml: venue name '{m}' is listed twice" for m in sorted({m for m in names if names.count(m) > 1})]
    problems += [f"data/taxonomy.yaml: venue '{v['id']}' has an unknown field '{v['field']}'" for v in tax["venues"] if v["field"] not in fields]
    if len({v["id"] for v in tax["venues"]}) != len(tax["venues"]):
        problems.append("data/taxonomy.yaml: a venue id is used twice")

    tasks = {v["id"] for f in tax["tags"] if f["facet"] == "task" for v in f["values"]}
    problems += [f"data/taxonomy.yaml: category '{c['id']}' has an unknown task '{c['task']}'" for col in COLLECTIONS for c in tax["categories"][col] if c.get("task") and c["task"] not in tasks]
    units = {c: {u for g in tax["units"][c] for u in g["units"]} for c in tax["units"]}
    dataset_ids = {p.stem for p in (root / "data" / "datasets").glob("*.yaml")}

    for col in COLLECTIONS:
        schema = Draft202012Validator(json.loads((ROOT / "schema" / f"{col}.schema.json").read_text(encoding="utf-8")))
        cats = {c["id"]: c for c in tax["categories"][col]}
        seen: dict[tuple, str] = {}
        for path in sorted((root / "data" / col).rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(root).as_posix()
            say = lambda msg: problems.append(f"{rel}: {msg}")  # noqa: B023,E731
            if path.suffix != ".yaml":
                say("only .yaml files belong here")
                continue
            try:
                e = read_yaml(path)
            except yaml.YAMLError as err:
                say(f"not valid YAML ({str(err).splitlines()[0]})")
                continue
            errors = sorted(schema.iter_errors(e), key=lambda x: list(map(str, x.path)))
            for err in errors:
                where = ".".join(map(str, err.path)) or "entry"
                say(f"{where}: {err.message[:200]}")
            if errors:
                continue
            if entry_path(root, col, e) != path:
                say(f"file should be {entry_path(root, col, e).relative_to(root).as_posix()}")
            if e["category"] not in cats:
                say(f"unknown category '{e['category']}'. Choose one of: {', '.join(sorted(cats))}")
            for t in e.get("tags", []):
                if t not in tags:
                    say(f"unknown tag '{t}'. Use a tag from data/taxonomy.yaml, or add it there")
            given = cats.get(e["category"], {}).get("task")
            if given and given in e.get("tags", []):
                say(f"leave out the tag '{given}': the category '{e['category']}' already gives it")
            for d in e.get("datasets", []):
                if d not in dataset_ids:
                    say(f"unknown dataset '{d}'. Use the file name of an entry in data/datasets, or add that entry first")
            for k in units if col == "datasets" else ():
                for part in filter(None, e.get(k, "").split("; ")):
                    unit = figure(part)["unit"]
                    if unit not in units[k]:
                        say(f"{k}: unknown unit '{unit}'. Use one of: {', '.join(sorted(units[k]))}")
            for f in e["verification"].get("unconfirmed", []):
                if f not in e:
                    say(f"verification.unconfirmed names '{f}', which the entry does not have")
            for s in e.get("sign_languages", []):
                if s not in langs:
                    say(f"unknown sign language '{s}'. Use an id from data/taxonomy.yaml, or add it there")
            for s in e.get("sources", []):
                if s not in sources:
                    say(f"unknown source '{s}' (see data/sources.yaml)")
            ver = e["verification"]
            if ver["status"] == "verified" and not ("checked" in ver and "url" in ver):
                say("a verified entry needs verification.checked and verification.url")
            dates = [e["added"], ver.get("checked"), e.get("start"), e.get("end")] + [d["date"] for d in e.get("deadlines", [])]
            for d in dates:
                if d and not _valid_date(d):
                    say(f"'{d}' is not a real date")
            if e.get("start") and e.get("end") and e["end"] < e["start"]:
                say("end is before start")
            keys = [("title", norm_title(e.get("title") or e["name"]))]
            keys += [(k, e["links"][k].lower()) for k in ("arxiv", "doi", "paper") if col == "papers" and k in e.get("links", {})]
            for key in keys:
                if key in seen:
                    say(f"duplicate {key[0]}: already in {seen[key]}")
                else:
                    seen[key] = rel
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    root = ap.parse_args().root.resolve()
    problems = check(root)
    for p in problems:
        print("✗", p)
    print(f"{len(problems)} problem(s)" if problems else "✓ all entries are valid")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
