#!/usr/bin/env python3
"""Turn a filled-in issue form into a data file.

Reads the issue text from the ISSUE_BODY environment variable (never from the command line, because
anyone can write an issue) and prints the path of the file it wrote.

    ISSUE_BODY="$(cat issue.md)" python scripts/issue_to_entry.py paper
"""
from __future__ import annotations

import os
import re
import sys

from common import ROOT, dump_yaml, entry_path, read_yaml, slugify, today

# Form heading -> field name. The headings must match .github/ISSUE_TEMPLATE/*.yml.
FIELDS = {
    "title": "title", "name": "name", "full name": "full_name", "authors": "authors", "year": "year", "venue": "venue",
    "category": "category", "tasks": "tasks", "tags": "tags", "datasets used": "datasets", "sign languages": "sign_languages", "arxiv id": "arxiv", "doi": "doi",
    "paper link": "paper", "code link": "code", "project or dataset page": "project", "hours": "hours", "samples": "samples",
    "good to know": "about",
    "vocabulary": "vocabulary", "signers": "signers", "licence": "license", "official website": "website",
    "place": "location", "first day": "start", "last day": "end", "deadlines": "deadlines", "scope": "scope",
}
KIND = {"paper": "papers", "dataset": "datasets", "event": "events"}


def parse(body: str) -> dict:
    out = {}
    for part in re.split(r"^### ", body.replace("\r\n", "\n"), flags=re.M)[1:]:
        head, _, value = part.partition("\n")
        value = value.strip()
        field = FIELDS.get(head.strip().lower())
        if field and value and value != "_No response_":
            out[field] = value
    return out


def to_entry(kind: str, f: dict) -> dict:
    split = lambda s, sep=r"[,\n]": [x.strip() for x in re.split(sep, s) if x.strip()]  # noqa: E731
    one = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731
    name = one(f.get("title") or f.get("name") or "")
    if not name:
        raise SystemExit("The form has no title or name.")
    year = re.search(r"\d{4}", f.get("year", ""))
    if not year:
        raise SystemExit("The form has no year.")
    e: dict = {"id": slugify(f"{year[0]}-{name}") if kind == "paper" else slugify(name)}
    e["title" if kind == "paper" else "name"] = name
    if kind == "paper":
        e["authors"] = [one(a) for a in split(f.get("authors", ""))]
    if kind == "event":
        e["full_name"] = one(f.get("full_name", name))
        e["scope"] = f.get("scope", "sign-language").split(" ")[0]
    e["year"] = int(year[0])
    e["category"] = f.get("category", "").split(" ")[0]
    tax = read_yaml(ROOT / "data" / "taxonomy.yaml")
    given = {c["id"]: c.get("task") for c in tax["categories"][KIND[kind]]}.get(e["category"])
    tasks = [t[0].lower() for t in (x.split(" ", 1) for x in split(f.get("tasks", "")))]
    tags = [t for t in dict.fromkeys(tasks + [t.lower() for t in split(f.get("tags", ""))]) if t != given]
    if tags:
        e["tags"] = tags
    if f.get("datasets"):
        e["datasets"] = [d.lower() for d in split(f["datasets"])]
    if f.get("sign_languages") or kind == "dataset":
        e["sign_languages"] = [s.lower() for s in split(f.get("sign_languages", ""))]
    for k in ("venue", "hours", "samples", "vocabulary", "signers", "about", "license", "location", "start", "end", "website"):
        if f.get(k):
            e[k] = one(f[k])
    if kind == "event":
        e["deadlines"] = []
        for line in split(f.get("deadlines", ""), r"\n"):
            m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})(?:\s+(\d{2}:\d{2}))?(?:\s+(AoE|UTC[+-]?\d*|[A-Z]{2,4}))?\s*[:,-]\s*(.+)", line)
            if not m:
                raise SystemExit(f"Cannot read this deadline: {line!r}. Write it as: 2027-05-28 23:59 AoE: Paper submission")
            e["deadlines"].append({k: v for k, v in {"label": one(m[4]), "date": m[1], "time": m[2], "timezone": m[3]}.items() if v})
    else:
        links = {k: one(f[k]) for k in ("arxiv", "doi", "paper", "code", "project") if f.get(k)}
        if "arxiv" in links:
            m = re.search(r"\d{4}\.\d{4,5}", links["arxiv"])
            links["arxiv"] = m[0] if m else links["arxiv"]
        if "doi" in links:
            links["doi"] = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", links["doi"])
        e["links"] = links
    e["added"] = today()
    e["verification"] = {"status": "submitted"}
    return e


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in KIND:
        raise SystemExit("usage: issue_to_entry.py paper|dataset|event")
    entry = to_entry(sys.argv[1], parse(os.environ.get("ISSUE_BODY", "")))
    path = entry_path(ROOT, KIND[sys.argv[1]], entry)
    if path.exists():
        raise SystemExit(f"{path.relative_to(ROOT)} already exists.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_yaml(entry), encoding="utf-8")
    print(path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
