# Contributing

Thank you for helping. Papers, datasets, events, tools and corrections are all welcome, also for your own work.

## Without Git

[Open a form](../../issues/new/choose), paste the details and send it. A maintainer looks at it and adds the label `accepted`; a bot then opens the pull request for you.

## With a pull request

1. Add **one YAML file per entry**. You can do this in the browser with *Add file → Create new file*.

   | Kind | Folder | File name |
   |---|---|---|
   | Paper | `data/papers/<year>/` | `<year>-<first-title-words>.yaml` |
   | Dataset | `data/datasets/` | `<name>.yaml` |
   | Event | `data/events/` | `<name>-<year>.yaml` |
   | Tool | `data/tools/` | `<name>.yaml` |
   | Community resource | `data/resources/` | `<name>.yaml` |

2. Copy an example from [`examples/`](examples) and fill it in. The `id` is the file name without `.yaml`.
3. Open the pull request. A check runs in about a minute and says exactly what to fix.

Do not edit anything in `lists/`. Those files are rebuilt from the data after the merge. `README.md` only introduces the project, so a new entry never needs a change there.

## Category and tags

- **Category:** exactly one, for the main contribution. A translation paper that also releases data is `translation`; a paper whose point is the data is `dataset-benchmark`.
- **Tags:** as many as apply, in four groups: task, input, method and topic.
- **Tasks:** `cslr`, `islr`, `slt`, `slp` and the rest of the *Task* group say which tasks the work takes on. The category gives the first one by itself: a `translation` paper is already tagged SLT, so write down only the others, such as `cslr` when it also reports recognition results.
- **Datasets:** `datasets` lists the entries of `data/datasets` that a paper trains on, tests on, extends or introduces. The dataset then shows the paper as well, so there is nothing to add on that side.
- **Summary:** one sentence in your own words, up to 220 characters: what was done and what came of it. Never copy from the abstract.
- **Dataset figures:** `hours`, `samples`, `vocabulary` and `signers` hold one number each, as the official page gives it, with `about` or `over` when the page is not exact. Keep the unit of the source: clips, sentences and tokens are not the same thing, and signs or glosses are not words, so the site never ranks one against another. Leave out what the page does not say; the site then shows it as not stated. Anything else goes in `about` in your own words. A number that comes from another list is named in `verification.unconfirmed`.
- **Venue:** write the usual short name, such as `CVPR` or `EMNLP Findings`. `venues` in the taxonomy file groups spellings and marks the major ones; that list is this project's own choice, so propose a change if one is missing.
- **Code:** put the authors' own repository in `links.code`. The site shows it next to the title and the *Has code* filter reads it, so there is no separate tag to keep in step. Leave out reimplementations by others. If the repository holds no code yet, only data or a promise to release it, leave `links.code` empty and use `links.project` instead when the page is still useful.
- **Expected deadlines:** if an event has not announced a date but its host conference has published one for its workshops, add `tentative: true` to that deadline and name the source in the `note`. The site marks it as expected.
- **Sign languages:** full-name ids such as `german` or `indian`, because abbreviations collide.

All of them are in [`data/taxonomy.yaml`](data/taxonomy.yaml). If a tag is missing, add it there in the same pull request and say why in one line.

## What we accept

- Work about signed languages. General gesture recognition or co-speech gesture belongs elsewhere.
- Papers with a public page: a proceedings page, a journal page, arXiv or OpenReview.
- Datasets with a page that says how to get them, even if access is on request.
- Events whose dates are on their own official site.

Please write neutrally: no "state of the art", no scores without a source.

## Check an imported entry

Entries with `status: imported` came from other lists and nobody has compared them yet. To check one:

1. Open its official page and compare the title, authors, year and links.
2. Correct what differs, and look at the category and tags. `verification.tags` says where they come from: `auto` was guessed from the title, `page` was taken by a tool from the official page (tags, languages, datasets and summary), `reviewed` was read by a person.
3. Set:

   ```yaml
   verification:
     status: verified
     checked: "2027-01-15"        # the day you looked
     url: https://arxiv.org/abs/2501.15187
     tags: reviewed
   ```

| Status | Meaning |
|---|---|
| `verified` | Title and authors (or dates and figures) match the page in `url`. For an arXiv page, the venue may still come from the source list. |
| `partial` | The page was read, but some fields are not on it. The `note` says which. |
| `imported` | Copied from another list, not compared. |
| `submitted` | New from a contributor, waiting for a maintainer. |

## Run it on your computer

```bash
python -m pip install -r requirements.txt
python scripts/validate.py
python scripts/build.py
python -m http.server -d _site 8000    # then open http://localhost:8000
python -m unittest discover tests
```
