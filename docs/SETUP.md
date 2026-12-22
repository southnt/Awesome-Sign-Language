# Setting up the repository (maintainer, once)

1. **Pages:** *Settings → Pages → Build and deployment → Source: GitHub Actions*.
2. **Let the bot open pull requests:** *Settings → Actions → General → Workflow permissions → Allow GitHub Actions to create and approve pull requests*. Without this, the forms still work but someone has to add the file by hand.
3. **Labels:** create `suggestion`, `paper`, `dataset`, `event`, `correction` and `accepted`. The forms use the first five; adding `accepted` starts the conversion to a pull request.
4. **If `main` is protected:** the publish workflow commits `lists/`. Let `github-actions[bot]` bypass the rule, or that step will fail.
5. **First page:** `home` in `site.yaml` is `explore` (three columns) or `timeline` (chart of the coming year). Both pages always exist.
6. **Name or address changed?** Edit `repo` in `site.yaml`, and the links in `README.md`.

## What runs by itself

| When | What |
|---|---|
| Every pull request | Entries are validated, tests run, the site is built |
| Every merge, and daily | Lists and website are rebuilt and published. `README.md` is never touched |
| Mondays | An issue lists new arXiv papers about sign language that are missing here |
| First of the month | An issue lists links that look dead |

GitHub pauses scheduled workflows in a public repository after 60 days without activity. Any commit, or the *Enable workflow* button in the Actions tab, starts them again.

## Weekly routine, about 15 minutes

1. Read the Monday issue and add what fits.
2. Look at open forms. Compare each with its official page, then add `accepted`.
3. Check a few entries with `status: imported`.
