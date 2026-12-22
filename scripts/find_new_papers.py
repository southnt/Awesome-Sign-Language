#!/usr/bin/env python3
"""List recent arXiv papers about sign language that are not in data/ yet, as a Markdown checklist.

It only suggests. A person decides what goes in.

    python scripts/find_new_papers.py --days 8 > report.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from common import load, norm_title

API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom"}
GUESS = [
    ("survey", r"survey|review"), ("dataset-benchmark", r"dataset|corpus|benchmark|metric|evaluat"),
    ("retrieval-segmentation", r"retrieval|spotting|segmentation"), ("production", r"production|generat|synthes|avatar"),
    ("isolated-recognition", r"isolated|word-level"), ("continuous-recognition", r"continuous"),
    ("translation", r"translat"), ("representation-learning", r"pre-?train|foundation|unified"), ("recognition-other", r"recogni|fingerspell"),
]


def fetch(limit: int) -> bytes:
    query = urllib.parse.urlencode({"search_query": 'all:"sign language"', "sortBy": "submittedDate", "sortOrder": "descending", "max_results": limit})
    with urllib.request.urlopen(urllib.request.Request(f"{API}?{query}", headers={"User-Agent": "awesome-sign-language"}), timeout=60) as r:
        return r.read()


def parse(xml: bytes) -> list[dict]:
    rows = []
    for e in ET.fromstring(xml).findall("a:entry", NS):
        m = re.search(r"abs/(\d{4}\.\d{4,5})", e.findtext("a:id", "", NS))
        if m:
            rows.append({"arxiv": m[1], "title": " ".join(e.findtext("a:title", "", NS).split()), "date": e.findtext("a:published", "", NS)[:10],
                         "authors": [a.findtext("a:name", "", NS) for a in e.findall("a:author", NS)], "abstract": e.findtext("a:summary", "", NS)})
    return rows


def new_ones(rows: list[dict], db: dict, since: str) -> list[dict]:
    ids = {p["links"].get("arxiv") for p in db["papers"]}
    titles = {norm_title(p["title"]) for p in db["papers"]}
    keep = [r for r in rows if r["date"] >= since and r["arxiv"] not in ids and norm_title(r["title"]) not in titles]
    return [r for r in keep if re.search(r"sign(ed)?[- ]languages?|\bsigners?\b|fingerspell|\bgloss", r["title"] + " " + r["abstract"], re.I)]


def safe(text: str) -> str:
    """Titles come from outside: no Markdown, HTML or @mentions."""
    return re.sub(r"([\\`*_\[\]()<>#|])", r"\\\1", text).replace("@", "@\u200b")


def report(rows: list[dict]) -> str:
    if not rows:
        return ""
    out = [f"{len(rows)} recent arXiv papers mention sign language and are not in the list. The category is a guess from the title.", ""]
    for r in rows:
        cat = next((c for c, rx in GUESS if re.search(rx, r["title"], re.I)), "not sure")
        who = r["authors"][0] + (" et al." if len(r["authors"]) > 1 else "") if r["authors"] else ""
        out.append(f"- [ ] [{safe(r['title'])}](https://arxiv.org/abs/{r['arxiv']}) {safe(who)}, {r['date']}. Suggested category: `{cat}`")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=8)
    ap.add_argument("--limit", type=int, default=100)
    a = ap.parse_args()
    since = (dt.date.today() - dt.timedelta(days=a.days)).isoformat()
    print(report(new_ones(parse(fetch(a.limit)), load(), since)), end="")


if __name__ == "__main__":
    main()
