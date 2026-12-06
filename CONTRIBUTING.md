# Contributing

The most useful contribution is a new source. The second most useful is a test
case that shows a real vacancy being rejected or a real duplicate surviving.

## Add a source

A source is a listing page shape. Open `src/jobs_in/sources/__init__.py` and add:

```python
class MyBoard(Source):
    name = "myboard"
    listing_url = "https://example.gov.in/latest-jobs/"
    # Only hrefs whose *path* matches this are treated as job rows.
    path_pattern = re.compile(r"^/jobs/[a-z0-9-]{6,}/?$")
```

Then append it to `ALL_SOURCES`. That is the whole change.

Before opening a pull request, check the page actually behaves the way the
parser expects:

```bash
python -m jobs_in.cli --source myboard --limit 5 --verbose
```

You want to see rows with real titles, and a rejection count that is mostly exam
notices and navigation links. If most real vacancies are being rejected, the
pattern or the junk filter needs a look — say so in the pull request rather than
loosening `_JUNK`, which is shared by every source.

### Source checklist

- [ ] The site's `robots.txt` allows the listing and detail pages.
- [ ] The listing page returns rows without a login, cookie wall or JavaScript
      render.
- [ ] `--source myboard --limit 5` returns five plausible vacancies.
- [ ] Job detail pages are on the same site, or link to the recruiter directly.
- [ ] No credentials, no proxy, no rotating user agents.

## Add a test

Tests are the specification. A parsing change without a test is a guess.

```bash
python -m pytest -q
```

Good tests here are short and quote a real string from a real page:

```python
def test_marathi_month_name() -> None:
    assert parse_date("१५ डिसेंबर २०२६") is None  # not supported, must not guess
```

## What not to change

- `parse_date` must return `None` when it cannot read a value with confidence. A
  wrong deadline is worse than a missing one.
- `is_junk` is shared. Add a narrow pattern, not a broad one; a broad
  `[class*=sidebar]` rule once deleted a whole vacancy table.
- Do not derive `state` from page text. A national post lists every state.
- Do not put a PDF in `apply_url`. A notice is not an application form.

## Style

- Python 3.11+, standard library first.
- `from __future__ import annotations` at the top of every module.
- Type hints on public functions.
- Comments explain *why*. The *what* is in the code.

## Reporting a bad row

Open an issue with the job's `id` from `data/jobs.json` and what is wrong with
it. That is enough to reproduce — the id points at the exact source row.
