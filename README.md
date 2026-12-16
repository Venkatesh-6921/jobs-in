# jobs-in

Live Indian government job vacancies as **one clean dataset** and **one command**.

Most job boards give you a headline. This gives you a closing date, a vacancy
count, the state, and a direct link to the recruiter — deduplicated across
sources, refreshed every day.

[![tests](https://github.com/Venkatesh-6921/jobs-in/actions/workflows/tests.yml/badge.svg)](https://github.com/Venkatesh-6921/jobs-in/actions/workflows/tests.yml)
[![refresh](https://github.com/Venkatesh-6921/jobs-in/actions/workflows/refresh.yml/badge.svg)](https://github.com/Venkatesh-6921/jobs-in/actions/workflows/refresh.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)
[![MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**[Browse the vacancies →](https://venkatesh-6921.github.io/jobs-in/)** — the same
list as a page you can filter by state and closing date. Static HTML that reads
`data/jobs.json` from this repository; no build step.

## Use the data

No install, no key, no signup:

```
https://raw.githubusercontent.com/Venkatesh-6921/jobs-in/main/data/jobs.json
https://raw.githubusercontent.com/Venkatesh-6921/jobs-in/main/data/jobs.csv
https://raw.githubusercontent.com/Venkatesh-6921/jobs-in/main/data/latest.json
```

```python
import json, urllib.request

url = "https://raw.githubusercontent.com/Venkatesh-6921/jobs-in/main/data/jobs.json"
data = json.load(urllib.request.urlopen(url))

for job in data["jobs"][:5]:
    print(job["last_date"], job["vacancies"], job["title"])
```

Or over CDN, with caching: `https://cdn.jsdelivr.net/gh/Venkatesh-6921/jobs-in@main/data/jobs.json`

## Run it yourself

```bash
git clone https://github.com/Venkatesh-6921/jobs-in
cd jobs-in
pip install -e ".[dev]"
jobs-in --limit 40
```

Not on PyPI yet — install from the clone.

```
deadline     vac  state          title
----------------------------------------------------------------------------
2026-12-11  1260  Delhi          DSSSB Jr Engineer, MTS Apply Online
2026-12-11    68  All India      SIDBI Assistant Manager Online Form 2026
2026-12-23     -  Uttar Pradesh  UPTET Feb 2027 Apply Online

3 live jobs
closing dates: 3/3 (100.0%)  ·  merged 0 duplicates  ·  6.6s
```

## CLI

| Flag | What it does |
| --- | --- |
| `--out DIR` | Write `jobs.json`, `jobs.csv` and `latest.json` |
| `--json` / `--csv` | Print to stdout instead |
| `--limit N` | Max rows per source (default 200) |
| `--source NAME` | `all`, or a comma-separated list |
| `--sources` | List the known sources and exit |
| `--no-detail` | Skip detail pages: fast, but no closing dates |
| `--days N` | Retire undated rows after N days (default 30) |
| `--state FILE` | Remember what has been seen before |
| `--verbose` | One line per source |

## The dataset

`data/jobs.json` is the source of truth; `data/jobs.csv` is the same rows for a
spreadsheet; `data/latest.json` is the run summary — counts, per-source totals,
errors, and the coverage number.

```json
{
  "meta": {
    "generated": "2026-12-06T17:23:51+00:00",
    "count": 86,
    "with_closing_date": 82,
    "closing_date_coverage_pct": 95.3,
    "fetched": 105,
    "duplicates_merged": 13,
    "dropped_expired": 6,
    "sources": {
      "sarkariresult": 0,
      "freejobalert": 60,
      "govtjobguru": 11,
      "indgovtjobs": 34
    },
    "source_errors": { "sarkariresult": "HTTP 403" }
  },
  "jobs": [ { "id": "…", "title": "…", "last_date": "2026-12-11", "…": "…" } ]
}
```

Those numbers move every day — `data/latest.json` is the canonical copy, and the
coverage block below is regenerated from it.

| Field | Notes |
| --- | --- |
| `id` | Stable hash of the normalised title + employer, so a row keeps its identity across daily refreshes. Not derived from the URL. |
| `title` | Headline, cleaned of the snippet that listing anchors wrap around it. |
| `organization` | The employer, preferring the page's own schema.org block over the aggregator's label. |
| `state`, `state_code` | `All India` plus `""` for a genuinely national post. Codes follow the 36 states and union territories. |
| `vacancies` | `null` when the page does not state a number. Never guessed from a year or a fee. |
| `last_date` | `YYYY-MM-DD`, or `null`. Read from the vacancy's own page. |
| `apply_url` | The recruiter's own form. A PDF notice is never put here. |
| `notice_url` | The official notification, when it is a PDF. |
| `qualification`, `first_seen`, `updated`, `source`, `description` | Supporting fields. |

## How it works

1. **Listing pass** — each source's index page, or its syndication feed where one
   exists, is parsed for job rows. Exam results, admit cards, syllabus pages and
   other housekeeping are dropped before they can reach the data (over 300
   rejected on a typical run, zero real vacancies lost).
2. **Detail pass** — every row that is still missing a date or a count is fetched
   from its own page. This is the step that produces the coverage number: a
   listing headline rarely says when applications close, but the vacancy page
   does. A feed that puts the closing date in the headline skips this entirely.
3. **Placement** — state and union territory are inferred from the headline and
   the employer, never from the page body (a national post lists every state).
4. **Merge** — the same post on four sites becomes one row, matched on
   closing date, distinctive shared words, vacancy count and employer — including
   the case where one site writes `NSC` and another writes
   `National Seeds Corporation`.

## Sources

| Source | Read from | What it adds |
| --- | --- | --- |
| sarkariresult.com | listing pages | central and state posts; the richest single feed |
| freejobalert.com | listing pages | state and central posts, with notification PDFs |
| govtjobguru.in | listing pages | a smaller set |
| indgovtjobs.in | Blogger feed | closing date and vacancy count already in the headline |

Adding one is about ten lines — see [CONTRIBUTING.md](CONTRIBUTING.md).

**One honest caveat.** `sarkariresult.com` answers `403` to Python's TLS stack from
GitHub's runners, while answering `200` to `curl` from the same machine and the
same user agent. Rather than impersonate a browser's TLS handshake to get around
that, the daily run records the failure in `latest.json` and carries on with the
other three sources. Run the CLI locally and you get all four.

## Coverage

The number is published, not hidden. If a source breaks, the next commit says
so.

<!-- stats:start -->
| | |
| --- | --- |
| Live vacancies | **111** |
| With a closing date | **101** (91.0%) |
| With a vacancy count | **97** |
| With a direct recruiter link | **105** |
| Duplicates merged | **28** |
| Expired rows dropped | **25** |
| Sources reached | freejobalert 60, govtjobguru 12, indgovtjobs 32, sarkariresult 60 |

Last refreshed: `2026-12-16T12:44:42+00:00`
<!-- stats:end -->

This table is rewritten by the daily refresh from `data/jobs.json`, so it
cannot drift from the data it describes.

The honest limitation: a listing site that blocks non-browser agents is skipped
rather than hammered, and a page that states its deadline only inside an image
cannot be read at all.

## Etiquette

- `robots.txt` is parsed and enforced, including wildcard rules.
- One request per host per second, with retries and a response size cap.
- The user agent is honest: `jobs-in/0.1` appended to a browser string, because
  at least one source returns `403` to a plain bot agent and the suffix still
  says who is calling.
- Only listing and vacancy pages are read. Nothing is submitted, logged in to,
  or scraped behind a form.

## Contributing

Adding a source is about ten lines. See [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
python scripts/check.py
```

That runs the test suite and checks the committed dataset against its own
metadata (counts, unique ids, closing-date coverage, per-source counts). It
exits non-zero if either half fails. To run only the tests: `python -m pytest -q`.

## License

MIT. The data is collected from public pages and belongs to the respective
departments and boards; this project only normalises it. Always confirm details
on the official notification before applying.
