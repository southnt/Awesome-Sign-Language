#!/usr/bin/env python3
"""Find dead links. Prints a Markdown report, or nothing when all is well.

Only "not found" answers and names that no longer resolve count as dead. Many publishers refuse
automated visits (403, 429), so those are counted but not reported as dead.

    python scripts/check_links.py [--only datasets events]
"""
from __future__ import annotations

import argparse
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from common import COLLECTIONS, load, urls_of


def probe(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "awesome-sign-language link check"})
    try:
        with urllib.request.urlopen(req, timeout=30):
            return "ok"
    except urllib.error.HTTPError as err:
        return f"dead ({err.code})" if err.code in (404, 410) else "refused"
    except urllib.error.URLError as err:
        return "dead (name not found)" if isinstance(err.reason, socket.gaierror) else "refused"
    except Exception:  # noqa: BLE001  a broken server must not stop the run
        return "refused"


def probe_host(jobs: list[tuple[str, str]]) -> list[tuple[str, str, str]]:
    out = []
    for i, (entry, url) in enumerate(jobs):
        if i:
            time.sleep(3 if "arxiv.org" in url else 1)  # one polite visitor per host
        out.append((entry, url, probe(url)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=COLLECTIONS, default=list(COLLECTIONS))
    db, hosts, seen = load(), defaultdict(list), set()
    for col in ap.parse_args().only:
        for e in db[col]:
            for url in urls_of(e).values():
                if url not in seen:
                    seen.add(url)
                    hosts[urllib.parse.urlsplit(url).hostname].append((f"{col}/{e['id']}", url))
    with ThreadPoolExecutor(16) as pool:
        results = [r for rows in pool.map(probe_host, hosts.values()) for r in rows]
    dead = sorted(r for r in results if r[2].startswith("dead"))
    print(f"{len(results)} links, {len(dead)} dead, {sum(r[2] == 'refused' for r in results)} refused the visit", file=sys.stderr)
    if dead:
        print(f"{len(dead)} links look dead. Please open each one before you change it.\n")
        for entry, url, why in dead:
            print(f"- [ ] `{entry}`: {url} {why}")


if __name__ == "__main__":
    main()
