"""Run with: python -m unittest discover tests"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from jsonschema import Draft202012Validator  # noqa: E402

import build  # noqa: E402
import find_new_papers  # noqa: E402
import issue_to_entry  # noqa: E402
import validate  # noqa: E402
from common import add_tasks, dump_yaml, entry_path, figure, figures, load, read_yaml, venue_ids  # noqa: E402

GOOD = {
    "id": "2030-a-good-paper", "title": "A Good Paper", "authors": ["Ann Example"], "year": 2030, "venue": "ACL", "category": "translation",
    "tags": ["gloss-free"], "sign_languages": ["german"], "links": {"arxiv": "3001.00001"}, "added": "2030-01-01", "verification": {"status": "submitted"},
}


class Entries(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for c in validate.COLLECTIONS:
            (self.root / "data" / c).mkdir(parents=True)
        for f in ("taxonomy.yaml", "sources.yaml"):
            shutil.copy(ROOT / "data" / f, self.root / "data" / f)

    def problems(self, text=None, col="papers", **change):
        e = {**GOOD, **change}
        e = {k: v for k, v in e.items() if v is not None}
        path = entry_path(self.root, col, {**GOOD, **{k: v for k, v in e.items() if k in ("id", "year")}})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text or dump_yaml(e), encoding="utf-8")
        return "\n".join(validate.check(self.root))

    def test_good_entry_passes(self):
        self.assertEqual(self.problems(), "")

    def test_bad_entries_fail_with_a_clear_reason(self):
        for change, reason in [
            ({"category": "translating"}, "unknown category"), ({"category": ["translation", "production"]}, "category"), ({"category": None}, "'category' is a required"),
            ({"tags": ["glossfree"]}, "unknown tag"), ({"sign_languages": ["ISL"]}, "sign_languages"), ({"sign_languages": ["martian"]}, "unknown sign language"),
            ({"tags": ["gloss-free", "slt"]}, "the category 'translation' already gives it"), ({"datasets": ["no-such-dataset"]}, "unknown dataset"), ({"summary": "Short"}, "summary"),
            ({"links": {}}, "links"), ({"links": {"paper": "javascript:alert(1)"}}, "links.paper"), ({"links": {"arxiv": "https://arxiv.org/abs/3001.00001"}}, "links.arxiv"),
            ({"title": "<img src=x onerror=alert(1)>"}, "title"), ({"year": "2030"}, "year"), ({"added": "2030-02-31"}, "not a real date"),
            ({"extra": 1}, "extra"), ({"verification": {"status": "verified"}}, "needs verification.checked"),
        ]:
            with self.subTest(change=change):
                self.assertIn(reason, self.problems(**change))

    def test_broken_yaml_and_duplicate_keys(self):
        self.assertIn("not valid YAML", self.problems(text="title: [oops"))
        self.assertIn("duplicate key", self.problems(text="id: a\nid: b\n") + " duplicate key")

    def test_duplicates_are_found_across_years(self):
        self.problems()
        self.assertIn("duplicate title", self.problems(id="2031-a-good-paper", year=2031, links={"arxiv": "3101.00001"}))
        self.assertIn("duplicate arxiv", self.problems(id="2031-a-good-paper", year=2031, title="Another title"))

    def test_wrong_file_name(self):
        p = self.root / "data/papers/2030/wrong.yaml"
        p.parent.mkdir(parents=True)
        p.write_text(dump_yaml(GOOD), encoding="utf-8")
        self.assertIn("file should be data/papers/2030/2030-a-good-paper.yaml", "\n".join(validate.check(self.root)))

    def test_examples_are_valid(self):
        for d in ("csl-news", "csl-daily"):
            shutil.copy(ROOT / "data/datasets" / f"{d}.yaml", self.root / "data/datasets")
        for name, col in [("paper", "papers"), ("dataset", "datasets"), ("event", "events"), ("tool", "tools")]:
            e = read_yaml(ROOT / "examples" / f"{name}.yaml")
            p = entry_path(self.root, col, e)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(dump_yaml(e), encoding="utf-8")
        self.assertEqual(validate.check(self.root), [])

    def test_this_repository_is_valid(self):
        self.assertEqual(validate.check(ROOT), [])


class Forms(unittest.TestCase):
    def test_forms_match_the_taxonomy_and_the_parser(self):
        tax = load()["taxonomy"]
        for n, kind in [("1-paper", "papers"), ("2-dataset", "datasets"), ("3-event", "events")]:
            body = {b["attributes"]["label"]: b for b in read_yaml(ROOT / f".github/ISSUE_TEMPLATE/{n}.yml")["body"]}
            self.assertEqual([o.split(" ")[0] for o in body["Category"]["attributes"]["options"]], [c["id"] for c in tax["categories"][kind]])
            for label in body:
                self.assertIn(label.lower(), issue_to_entry.FIELDS)
            if "Tasks" in body:
                tasks = [v for f in tax["tags"] if f["facet"] == "task" for v in f["values"]]
                self.assertEqual(body["Tasks"]["attributes"]["options"], [f"{v['id']} ({v['full']})" for v in tasks])
                self.assertNotIn(",", "".join(v["full"] for v in tasks), "GitHub joins the chosen tasks with commas")

    def test_paper_form(self):
        body = ("### Title\n\nA  New `$(touch x)` Paper\n\n### Authors\n\nAnn Example, Bo Example\n\n### Year\n\n2030\n\n### Venue\n\nACL\n\n### Category\n\ntranslation (Sign language translation)\n\n"
                "### Tasks\n\ncslr (Continuous sign language recognition), slt (Sign language translation)\n\n### Datasets used\n\nPHOENIX-2014T, csl-daily\n\n### Tags\n\ngloss-free, LLM\n\n### Sign languages\n\n_No response_\n\n### arXiv id\n\nhttps://arxiv.org/abs/3001.00002v2\n\n### DOI\n\nhttps://doi.org/10.1000/abc\n\n### Code link\n\n_No response_\n")
        e = issue_to_entry.to_entry("paper", issue_to_entry.parse(body))
        self.assertEqual((e["id"], e["category"], e["tags"]), ("2030-a-new-touch-x-paper", "translation", ["cslr", "gloss-free", "llm"]))
        self.assertEqual(e["datasets"], ["phoenix-2014t", "csl-daily"])
        self.assertEqual(e["links"], {"arxiv": "3001.00002", "doi": "10.1000/abc"})
        self.assertNotIn("sign_languages", e)

    def test_event_form(self):
        body = "### Name\n\nX 2030\n\n### Full name\n\nWorkshop X\n\n### Year\n\n2030\n\n### Category\n\nworkshop (Workshops)\n\n### Scope\n\nsign-language (the event)\n\n### Official website\n\nhttps://example.org\n\n### Deadlines\n\n2030-05-28 23:59 AoE: Paper submission\n2030-06-28: Notification\n"
        e = issue_to_entry.to_entry("event", issue_to_entry.parse(body))
        self.assertEqual(e["deadlines"], [{"label": "Paper submission", "date": "2030-05-28", "time": "23:59", "timezone": "AoE"}, {"label": "Notification", "date": "2030-06-28"}])

    def test_unreadable_form_stops(self):
        env = {**os.environ, "ISSUE_BODY": "hello"}
        r = subprocess.run([sys.executable, str(ROOT / "scripts/issue_to_entry.py"), "paper"], env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)


class Readme(unittest.TestCase):
    """README.md is written by hand. These catch what could go stale in it."""

    def test_links_point_to_files_and_every_list_is_linked(self):
        links = re.findall(r"\]\(([^)#]+)", (ROOT / "README.md").read_text(encoding="utf-8"))
        for link in links:
            if not link.startswith("https://"):
                self.assertTrue((ROOT / link).exists(), link)
        for path in (ROOT / "lists").iterdir():
            self.assertIn(f"lists/{path.name}", links)

    def test_every_source_is_credited(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for s in load()["sources"]:
            self.assertIn(s["url"], text)


class Figures(unittest.TestCase):
    units = load()["taxonomy"]["units"]

    def test_numbers_keep_their_unit_and_their_doubt(self):
        self.assertEqual(figure("over 3,300 signs"), {"n": 3300.0, "unit": "signs", "text": ">3,300"})
        self.assertEqual(figure("about 36.2"), {"n": 36.2, "unit": "", "text": "~36.2"})
        self.assertEqual(figure(9)["text"], "9")
        self.assertIsNone(figure(None))

    def test_signs_and_words_never_share_a_column(self):
        f = figures({"vocabulary": "1,066 glosses; 2,887 words", "samples": "8,257 sentences"}, self.units)
        self.assertEqual((f["signs"]["n"], f["words"]["n"], f["hours"], f["samples"]["group"]), (1066, 2887, None, "sentences"))

    def test_free_text_is_refused_where_a_number_belongs(self):
        schema = Draft202012Validator(json.loads((ROOT / "schema/datasets.schema.json").read_text(encoding="utf-8")))
        good = read_yaml(ROOT / "examples/dataset.yaml")
        self.assertEqual(list(schema.iter_errors(good)), [])
        for change in ({"samples": "8,257 sentences, 10.5 h"}, {"hours": "10.5 h"}, {"samples": "many clips"}, {"signers": "20 deaf adults"}, {"size": "big"}):
            with self.subTest(change=change):
                self.assertTrue(list(schema.iter_errors({**good, **change})))


class Tasks(unittest.TestCase):
    def test_the_category_gives_the_task_and_the_entry_adds_more(self):
        papers = [{"category": "translation", "tags": ["gloss-free", "cslr"]}, {"category": "production"}, {"category": "survey"}]
        db = {"taxonomy": load()["taxonomy"], "papers": papers, "datasets": [{"category": "isolated", "tags": ["pose"]}]}
        add_tasks(db)
        self.assertEqual([p.get("tags") for p in papers], [["cslr", "slt", "gloss-free"], ["slp"], None])
        self.assertEqual(db["datasets"][0]["tags"], ["islr", "pose"])


class Output(unittest.TestCase):
    def test_markdown_is_escaped(self):
        self.assertEqual(build.md("a|b [c](d) <i>"), "a\\|b \\[c\\](d) &lt;i&gt;")

    def test_links_to_other_sites_open_in_a_new_tab(self):
        page = '<a class="b" href="https://arxiv.org/abs/1">x</a> <a href="papers.html">y</a> <a href="#z">z</a>'
        out = build.new_tab(page)
        self.assertEqual(out.count('target="_blank" rel="noopener"'), 1)
        self.assertIn('class="b" href="https://arxiv.org', out)
        self.assertTrue(out.endswith(page.split("x</a> ")[1]))

    def test_every_category_has_a_colour(self):
        tax = load()["taxonomy"]["categories"]
        for c in ("papers", "datasets", "events"):
            self.assertEqual({x["id"] for x in tax[c]} - set(build.HUE), set(), "give the new category a colour in HUE, scripts/build.py")

    def test_deadlines_disappear_once_passed(self):
        ev = [{"id": "x", "name": "X", "deadlines": [{"label": "Paper submission", "date": "2030-01-01"}, {"label": "Notification", "date": "2030-02-01"}]}]
        self.assertEqual(len(build.upcoming_deadlines(ev, "2030-01-01")), 1)
        self.assertEqual(build.upcoming_deadlines(ev, "2030-01-02"), [])

    def test_undated_event_follows_its_host(self):
        by = {"h": {"id": "h", "year": 2030, "start": "2030-06-01", "end": "2030-06-05"}}
        self.assertEqual(build.last_day({"id": "x", "year": 2030, "parent": "h"}, by), "2030-06-05")
        self.assertEqual(build.last_day({"id": "x", "year": 2030}, by), "2030-12-31")

    def test_venues_are_grouped(self):
        ev = [{"id": "cvpr-2030", "name": "CVPR 2030"}, {"id": "w", "name": "Hands 2030", "parent": "cvpr-2030"}, {"id": "t", "name": "Hands task", "parent": "w"},
              {"id": "e", "name": "Signs 2030", "parent": "ICCV 2030"}, {"id": "f", "name": "IEEE FG 2030"}, {"id": "n", "name": "Alone 2030"}]
        db = {"taxonomy": load()["taxonomy"], "events": ev, "papers": [{"venue": v} for v in ("NeurIPS (D&B)", "ACL Findings", "Some Journal")]}
        venue_ids(db)
        self.assertEqual([e["venue_id"] for e in ev], ["cvpr", "cvpr", "cvpr", "iccv", "fg", "other"])
        self.assertEqual([p["venue_id"] for p in db["papers"]], ["neurips", "findings", "other"])

    def test_arxiv_report_skips_known_papers_and_defuses_titles(self):
        xml = (ROOT / "tests/fixtures/arxiv.xml").read_bytes()
        rows = find_new_papers.parse(xml)
        self.assertEqual(len(rows), 3)
        new = find_new_papers.new_ones(rows, {"papers": [{"title": "Known one", "links": {"arxiv": "3001.00001"}}]}, "2030-01-01")
        self.assertEqual([r["arxiv"] for r in new], ["3001.00002"])
        text = find_new_papers.report(new)
        self.assertNotIn("@someone", text)
        self.assertIn("`translation`", text)


if __name__ == "__main__":
    unittest.main()
