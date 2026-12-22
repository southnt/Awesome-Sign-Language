#!/usr/bin/env python3
"""Turn data/ into lists/*.md and the website in _site/. README.md is written by hand.

    python scripts/build.py              # everything
    python scripts/build.py --docs-only  # lists/ only
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
from collections import Counter

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from common import COLLECTIONS, ROOT, add_tasks, figure, figures, load, main_url, read_yaml, today, urls_of, venue_ids

LABEL = {"paper": "Paper", "doi": "DOI", "arxiv": "arXiv", "code": "Code", "project": "Page", "download": "Download", "website": "Website"}
# Six hues: neighbours on the category bar stay apart for colour-blind readers. A new category falls back to "people".
HUE = {
    "isolated-recognition": "recognition", "continuous-recognition": "recognition", "recognition-other": "recognition",
    "translation": "translation", "production": "production", "retrieval-segmentation": "learning", "representation-learning": "learning",
    "dataset-benchmark": "data", "survey": "people", "linguistics": "people", "community-ethics": "people",
    "isolated": "recognition", "continuous": "translation", "fingerspelling": "production", "lexicon-corpus": "learning", "motion-production": "data",
    "conference": "recognition", "workshop": "translation", "shared-task": "production",
}
PAGES = [("explore", "Explore"), ("timeline", "Timeline"), ("papers", "Papers"), ("datasets", "Datasets"), ("events", "Events"), ("tools", "Tools and community"), ("contribute", "Contribute")]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def md(text) -> str:
    """Escape text for a Markdown table cell or list item."""
    out = str(text)
    for ch in "\\|[]*_`":
        out = out.replace(ch, "\\" + ch)
    return out.replace("<", "&lt;").replace(">", "&gt;")


def md_url(url: str) -> str:
    return url.replace("(", "%28").replace(")", "%29").replace("|", "%7C")


def nice_date(iso: str | None) -> str:
    if not iso:
        return ""
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def date_range(e: dict) -> str:
    s, f = e.get("start"), e.get("end")
    if not s:
        return e.get("dates_text", "Dates not announced")
    if not f or f == s:
        return nice_date(s)
    a, b = dt.date.fromisoformat(s), dt.date.fromisoformat(f)
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day} to {nice_date(f)}"
    return f"{a.day} {MONTHS[a.month - 1]}{'' if a.year == b.year else ' ' + str(a.year)} to {nice_date(f)}"


def new_tab(page: str) -> str:
    """Links that leave the site open in a new tab; #newtab says so to screen readers."""
    return re.sub(r'<a (?=[^>]*\bhref="https?://)', '<a target="_blank" rel="noopener" aria-describedby="newtab" ', page)


def authors(e: dict, n: int = 4) -> str:
    a = e.get("authors", [])
    if len(a) <= n:
        return ", ".join(a)
    return ", ".join(a[: n - 1]) + ", et al."


NOT_A_SUBMISSION = ("notif", "camera", "regist", "confirm", "interpreter", "published", "proceedings", "rebuttal")


def is_submission(deadline: dict) -> bool:
    return not any(w in deadline["label"].lower() for w in NOT_A_SUBMISSION)


def upcoming_deadlines(events: list[dict], now: str) -> list[dict]:
    """Submission deadlines still ahead. The rest stays on the events page and in the calendar."""
    rows = [{**d, "event": e} for e in events for d in e["deadlines"] if d["date"] >= now and is_submission(d)]
    return sorted(rows, key=lambda r: (r["date"], r["event"]["name"]))


def timeline(events: list[dict], now: str, months: int = 12) -> dict:
    """Positions (in percent) for the home page chart: a row per upcoming sign language event."""
    t0 = dt.date.fromisoformat(now).replace(day=1)
    ticks, y, m = [], t0.year, t0.month
    for _ in range(months + 1):
        ticks.append(dt.date(y, m, 1))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    span = (ticks[-1] - t0).days
    pos = lambda iso: round((dt.date.fromisoformat(iso) - t0).days / span * 100, 2)  # noqa: E731
    last = ticks[-1].isoformat()
    rows = []
    for e in events:
        if e["scope"] != "sign-language":
            continue
        dl = [{**d, "x": pos(d["date"]), "text": d["label"].replace(" submission", "") + ", " + nice_date(d["date"])[:-5]} for d in e["deadlines"] if now <= d["date"] < last and is_submission(d)]
        bar = None
        if e.get("start") and now <= e.get("end", e["start"]) and e["start"] < last:
            x = max(pos(e["start"]), 0)
            bar = {"x": x, "text": date_range(e)[:-5], "w": max(pos(min(e.get("end", e["start"]), last)) - x, 0.9)}
        if dl or bar:
            rows.append({"event": e, "deadlines": dl, "bar": bar, "first": min([d["date"] for d in dl] + ([e["start"]] if bar else []))})
    rows.sort(key=lambda r: r["first"])
    return {"rows": rows, "today": pos(now), "ticks": [{"x": round((t - t0).days / span * 100, 2), "label": MONTHS[t.month - 1] + (f" {t.year}" if t.month == 1 else "")} for i, t in enumerate(ticks[:-1])]}


def last_day(e: dict, by_id: dict) -> str:
    """The day an event is over. An undated one borrows its host's dates, else the end of its year."""
    if e.get("end") or e.get("start"):
        return e.get("end") or e["start"]
    host = by_id.get(e.get("parent"))
    return last_day(host, by_id) if host and host is not e else f"{e['year']}-12-31"


def ics(events: list[dict], now: str) -> str:
    esc = lambda s: s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")  # noqa: E731

    def fold(line: str) -> str:
        out, cur = [], ""
        for ch in line:
            if len((cur + ch).encode()) > 73:
                out.append(cur)
                cur = " "
            cur += ch
        return "\r\n".join(out + [cur])

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//awesome-sign-language//events//EN", "X-WR-CALNAME:Sign language research: deadlines and events"]

    def add(uid, start, end, summary, desc, url, stamp):
        stop = (dt.date.fromisoformat(end) + dt.timedelta(days=1)).strftime("%Y%m%d")
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}@awesome-sign-language", f"DTSTAMP:{stamp.replace('-', '')}T000000Z", f"DTSTART;VALUE=DATE:{start.replace('-', '')}", f"DTEND;VALUE=DATE:{stop}", f"SUMMARY:{esc(summary)}", f"DESCRIPTION:{esc(desc)}", f"URL:{url}", "END:VEVENT"])

    for e in events:
        stamp = e["verification"].get("checked", e["added"])
        for i, d in enumerate(e["deadlines"]):
            if d["date"] < now:
                continue
            when = " ".join(filter(None, [d.get("time"), d.get("timezone")])) or "time zone not stated"
            add(f"{e['id']}-d{i}", d["date"], d["date"], f"{e['name']}: {d['label']}", f"Deadline ({when}). Confirm on the official site.", e["website"], stamp)
        if e.get("start"):
            add(e["id"], e["start"], e.get("end", e["start"]), e["name"], e["full_name"] + (". " + e["location"] if e.get("location") else ""), e["website"], stamp)
    return "\r\n".join(fold(x) for x in lines + ["END:VCALENDAR"]) + "\r\n"


def atom(papers: list[dict], base: str, now: str) -> str:
    from xml.sax.saxutils import escape, quoteattr

    items = "".join(
        f"<entry><title>{escape(p['title'])}</title><id>{escape(base)}papers.html#{p['id']}</id><updated>{p['added']}T00:00:00Z</updated>"
        f"<link href={quoteattr(main_url(p))}/><author><name>{escape(authors(p) or 'Unknown')}</name></author><summary>{escape(p['venue'])} {p['year']}</summary></entry>"
        for p in papers
    )
    return f'<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Awesome Sign Language: papers</title><id>{escape(base)}</id><updated>{now}T00:00:00Z</updated><link rel="self" href={quoteattr(base + "feed.xml")}/>{items}</feed>'


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs-only", action="store_true")
    args = ap.parse_args()

    cfg, db, now = read_yaml(ROOT / "site.yaml"), load(), today()
    tax = db["taxonomy"]
    venue_ids(db)
    add_tasks(db)
    for d in (d for e in db["events"] for d in e["deadlines"] if d.get("tentative")):
        d["label"] += " (expected)"
    owner, name = cfg["repo"].split("/")
    base = f"https://{owner.lower()}.github.io/{name}/"
    repo_url = f"https://github.com/{cfg['repo']}"

    db["papers"].sort(key=lambda p: p["title"].lower())
    db["papers"].sort(key=lambda p: (p["year"], p["links"].get("arxiv", "") if p["year"] >= 2020 else ""), reverse=True)
    db["events"].sort(key=lambda e: (e.get("start") or f"{e['year']}-12-31", e["name"]))
    for c in ("tools", "resources"):
        db[c].sort(key=lambda x: x["name"].lower())

    by_id = {e["id"]: e for e in db["events"]}
    used = Counter(d for p in db["papers"] for d in p.get("datasets", []))
    newest = lambda d: (-d["year"], d["name"].lower())  # noqa: E731
    db["datasets"].sort(key=newest)
    most_used = sorted(db["datasets"], key=lambda d: (-used[d["id"]], *newest(d)))
    hue = lambda c: HUE.get(c, "people")  # noqa: E731
    ahead = upcoming_deadlines(db["events"], now)
    first_due = {d["event"]["id"]: d for d in reversed(ahead)}
    ctx = {
        "cfg": cfg, "db": db, "tax": tax, "now": now, "base": base, "repo_url": repo_url, "pages": PAGES, "label": LABEL,
        "cat": {c: {x["id"]: x for x in tax["categories"][c]} for c in COLLECTIONS},
        "tag": {v["id"]: {**v, "facet": f["facet"]} for f in tax["tags"] for v in f["values"]},
        "major": {v["id"] for v in tax["venues"] if v.get("major")},
        "lang": {s["id"]: s for s in tax["sign_languages"]},
        "count": {c: {k: Counter(e[k] for e in db[c]) for k in ("category",)} for c in COLLECTIONS},
        "tag_count": {c: Counter(t for e in db[c] for t in e.get("tags", [])) for c in COLLECTIONS},
        "lang_count": {c: Counter(s for e in db[c] for s in e.get("sign_languages", [])) for c in COLLECTIONS},
        "verified": {c: sum(e["verification"]["status"] == "verified" for e in db[c]) for c in COLLECTIONS},
        "fig": {d["id"]: figures(d, tax["units"]) for d in db["datasets"]}, "used": used, "most_used": most_used, "dataset": {d["id"]: d for d in db["datasets"]},
        "hue": hue, "due": first_due, "deadlines": ahead, "timeline": timeline(db["events"], now),
        "upcoming": [e for e in db["events"] if last_day(e, by_id) >= now],
        "past": [e for e in db["events"] if last_day(e, by_id) < now][::-1],
        "latest": db["papers"][: cfg["latest_papers"]],
        "explore": {
            "tax": {c: [{**{k: x[k] for k in ("id", "name", "short")}, "hue": hue(x["id"]), "task": x.get("task")} for x in tax["categories"][c]] for c in ("papers", "datasets", "events")},
            "facets": [{"name": f["name"], "values": [{k: v[k] for k in ("id", "name", "full") if k in v} for v in f["values"]]} for f in tax["tags"]],
            "venues": [{"name": f["name"], "values": [{"id": v["id"], "name": v["name"], "major": bool(v.get("major"))} for v in tax["venues"] if v["field"] == f["id"]]} for f in tax["venue_fields"]] + [{"name": "Everything else", "values": [{"id": "other", "name": "Other venues", "major": False}]}],
            "langs": {s["id"]: [s["abbr"], s["name"]] for s in tax["sign_languages"]},
            "sources": {s["id"]: [s["name"], s["url"]] for s in db["sources"]},
            "deadlines": [{**{k: v for k, v in d.items() if k != "event"}, "id": d["event"]["id"]} for d in ahead],
            "sampleGroups": [[g["id"], g["name"]] for g in tax["units"]["samples"]],
            "undated": [e["id"] for e in db["events"] if last_day(e, by_id) >= now and not any(is_submission(d) for d in e["deadlines"])],
            "edit": f"{repo_url}/edit/{cfg['branch']}/data/",
        },
        "example": (ROOT / "examples" / "paper.yaml").read_text(encoding="utf-8"),
    }

    def env(folder, html):
        e = Environment(loader=FileSystemLoader(ROOT / folder), undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True, autoescape=select_autoescape(default=html, default_for_string=html))
        e.filters.update(langs=lambda ids: [ctx["lang"][i] for i in ids], md=md, md_url=md_url, nice_date=nice_date, authors=authors)
        e.globals.update(figure=figure, days_to=lambda iso: (dt.date.fromisoformat(iso) - dt.date.fromisoformat(now)).days, urls_of=urls_of, main_url=main_url, date_range=date_range, raw=Markup)
        return e

    docs = env("templates", False)
    lists = ROOT / "lists"
    lists.mkdir(exist_ok=True)
    for c in tax["categories"]["papers"]:
        text = docs.get_template("papers.md.j2").render(ctx, c=c, entries=[p for p in db["papers"] if p["category"] == c["id"]])
        (lists / f"papers-{c['id']}.md").write_text(text.strip() + "\n", encoding="utf-8")
    for n in ("datasets", "events", "tools"):
        (lists / f"{n}.md").write_text(docs.get_template(f"{n}.md.j2").render(ctx).strip() + "\n", encoding="utf-8")
    print("wrote", len(list(lists.iterdir())), "files in lists/")
    if args.docs_only:
        return

    out = ROOT / "_site"
    shutil.copytree(ROOT / "site" / "static", out / "static", dirs_exist_ok=True)
    (out / "data.json").write_text(json.dumps({c: db[c] for c in COLLECTIONS}, ensure_ascii=False), encoding="utf-8")
    # GitHub Pages lets browsers keep files for ten minutes; the stamp makes a new page ask for its own files.
    stamped = [out / "data.json", *sorted((out / "static").glob("*.css")), *sorted((out / "static").glob("*.js"))]
    html = env("site/templates", True)
    html.globals["v"] = hashlib.sha256(b"".join(f.read_bytes() for f in stamped)).hexdigest()[:10]
    for page, title in PAGES:
        (out / f"{page}.html").write_text(new_tab(html.get_template(f"{page}.html").render(ctx, page=page, page_title=title)), encoding="utf-8")
    home = cfg["home"]
    if home not in ("explore", "timeline"):
        raise SystemExit("site.yaml: home must be explore or timeline")
    shutil.copy(out / f"{home}.html", out / "index.html")
    (out / "events.ics").write_text(ics(ctx["upcoming"], now), encoding="utf-8", newline="")
    (out / "feed.xml").write_text(atom(ctx["latest"], base, now), encoding="utf-8")
    (out / ".nojekyll").touch()
    print("wrote", len(PAGES), "pages to _site/")


if __name__ == "__main__":
    main()
