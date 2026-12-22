"""Loading helpers shared by every script. Data lives in data/<collection>/**/<id>.yaml."""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
COLLECTIONS = ("papers", "datasets", "events", "tools", "resources")


class _Loader(yaml.SafeLoader):
    """SafeLoader that keeps dates as text and refuses duplicate keys."""


_Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:timestamp"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _no_duplicates(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"duplicate key: {key}", key_node.start_mark)
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


_Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_duplicates)


def read_yaml(path: Path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)


def dump_yaml(entry: dict) -> str:
    return yaml.safe_dump(entry, sort_keys=False, allow_unicode=True, width=1000)


def entry_path(root: Path, collection: str, entry: dict) -> Path:
    base = root / "data" / collection
    return base / str(entry["year"]) / f"{entry['id']}.yaml" if collection == "papers" else base / f"{entry['id']}.yaml"


def load(root: Path = ROOT) -> dict:
    """Return {collection: [entries]} plus the taxonomy and the source lists."""
    out = {c: [read_yaml(p) for p in sorted((root / "data" / c).rglob("*.yaml"))] for c in COLLECTIONS}
    out["taxonomy"] = read_yaml(root / "data" / "taxonomy.yaml")
    out["sources"] = read_yaml(root / "data" / "sources.yaml")
    return out


def norm_title(title: str) -> str:
    t = unicodedata.normalize("NFKD", title).lower()
    return re.sub(r"[^a-z0-9]+", "", t)


def venue_ids(db: dict) -> None:
    """Add venue_id to papers and events, so both can be filtered by conference. "other" if not in the taxonomy."""
    known = {m: v["id"] for v in db["taxonomy"]["venues"] for m in v["match"]}
    for p in db["papers"]:
        p["venue_id"] = known.get(p["venue"], "other")
    events = {e["id"]: e for e in db["events"]}
    series = lambda name: known.get(re.sub(r"\s*\(?\b20\d\d\)?$", "", name))  # noqa: E731

    def of(e: dict, depth: int = 0) -> str | None:
        """An event's own series, else that of the conference that hosts it."""
        own, host = series(e["name"]), e.get("parent")
        if own or not host or depth > 3:
            return own
        return of(events[host], depth + 1) if host in events else series(host)

    for e in db["events"]:
        e["venue_id"] = of(e) or "other"


def add_tasks(db: dict) -> None:
    """Put the task tag of the category in front of the entry's own tags, and all tags in taxonomy order."""
    order = {v["id"]: i for i, v in enumerate(v for f in db["taxonomy"]["tags"] for v in f["values"])}
    for col in ("papers", "datasets"):
        task = {c["id"]: c.get("task") for c in db["taxonomy"]["categories"][col]}
        for e in db[col]:
            tags = {*e.get("tags", []), task.get(e["category"])} - {None}
            if tags:
                e["tags"] = sorted(tags, key=order.__getitem__)


FIGURE = re.compile(r"(?:(about|over) )?(\d[\d,]*(?:\.\d+)?)(?: (.+))?")


def figure(text) -> dict | None:
    """"over 3,300 signs" -> its number, its unit and the short form shown in tables."""
    m = FIGURE.fullmatch(str(text)) if text not in (None, "") else None
    if not m:
        return None
    return {"n": float(m[2].replace(",", "")), "unit": m[3] or "", "text": {"about": "~", "over": ">", None: ""}[m[1]] + m[2]}


def figures(d: dict, units: dict) -> dict:
    """The comparable numbers of a dataset. Signs and words are two columns, because one is not a count of the other."""
    kind = {(col, u): g["id"] for col in units for g in units[col] for u in g["units"]}
    out = {k: figure(d.get(k)) for k in ("hours", "samples", "signers")} | {"signs": None, "words": None}
    if out["samples"]:
        out["samples"]["group"] = kind[("samples", out["samples"]["unit"])]
    for part in filter(None, d.get("vocabulary", "").split("; ")):
        f = figure(part)
        out[kind[("vocabulary", f["unit"])]] = f
    return out


def slugify(text: str, limit: int = 60) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    if len(t) > limit:
        t = t[:limit].rsplit("-", 1)[0]
    return t


def urls_of(entry: dict) -> dict:
    """Every link of an entry as a full URL, best paper link first."""
    links, out = entry.get("links", {}), {}
    if "paper" in links:
        out["paper"] = links["paper"]
    if "doi" in links:
        out["doi"] = "https://doi.org/" + links["doi"]
    if "arxiv" in links:
        out["arxiv"] = "https://arxiv.org/abs/" + links["arxiv"]
    for k in ("code", "project", "download"):
        if k in links:
            out[k] = links[k]
    if "website" in entry:
        out["website"] = entry["website"]
    return out


def main_url(entry: dict) -> str:
    return next(iter(urls_of(entry).values()), "")


def today() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()
