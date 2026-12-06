# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML, CSS and JavaScript. No build step, no framework, served by GitHub
Pages from the repository root. CDN for webfonts and Fuse.js only; the data is
same-origin (`data/jobs.json`). Chosen because the daily refresh already commits
the JSON, so the page can never disagree with the dataset it ships with.

## Users

**Primary — the applicant.** An Indian government-job seeker, usually on a
mid-range Android phone on mobile data, arriving from WhatsApp, Telegram or a
search result. They have one question: does this post close soon, and where do I
apply? They stay under two minutes and may never scroll past the first screen.

**Secondary — the developer.** Someone evaluating or consuming the dataset who
wants to see coverage, freshness and per-source honesty before trusting it.

## Product Purpose

Turn four noisy Indian job boards into one dated, deduplicated index that a
person can scan and a program can consume. Success is a visitor finding a
vacancy that closes this week and reaching its notice without meeting a
duplicate row, a guessed date or a dead link.

## Positioning

The closing date is the product. Most aggregators publish headlines and bury
deadlines; jobs-in fetches each vacancy's own page to attach one, reports
per-source coverage honestly, and ships the same rows as JSON and CSV. A
competitor can copy the layout, not the dated, deduplicated dataset behind it.

## Operating Context

- GitHub Actions refreshes at 01:30 UTC (07:00 IST) and commits `data/jobs.json`,
  `data/jobs.csv`, `data/latest.json` and a regenerated README coverage block.
- A run can lose a source: `sarkariresult` answers 403 to httpx from GitHub's
  runners. Per-source counts and `source_errors` are published; the page must
  show them rather than hide them.
- Deadlines are India dates. "Today" means Asia/Kolkata, wherever the reader is.
- People share a single vacancy or a filtered view over WhatsApp, so filters and
  the open vacancy must survive in the URL.

## Capabilities and Constraints

- Fields: `id`, `title`, `organization`, `state`, `state_code`, `vacancies`,
  `qualification`, `last_date`, `apply_url`, `notice_url`, `source`,
  `first_seen`, `updated`, `description`.
- Four sources: sarkariresult, freejobalert, govtjobguru, indgovtjobs.
- No accounts, no saved searches, no server. Client-side filtering over one
  ~75 KB JSON file of fewer than 150 rows.
- `vacancies`, `qualification` and `last_date` can be empty. Never invent or
  infer them for display.
- The browser never contacts a source site; every outbound link is a plain link.

## Brand Commitments

- Name: `jobs-in`, lowercase with a hyphen. The repo, CLI and site share it.
- Voice: plain, exact, unexcited. Say what is known, and say what is missing.
  No superlatives, no growth claims, no urgency theatre.
- Author: Maragada Venkatesh (GitHub `Venkatesh-6921`).
- Must never imply official affiliation with a government body.

## Evidence on Hand

- Real data: `data/jobs.json`, `data/latest.json`, the README coverage block.
- Real proof: 108 passing tests, green CI on Python 3.11–3.13, a daily commit
  history, MIT licence.
- No testimonials, user counts or press. Do not invent them.

## Product Principles

1. The deadline is the primary fact; every list is ordered by it until the
   reader chooses otherwise.
2. Show what is missing. A blank count beats a guessed one, and a failed source
   is named, not hidden.
3. Two minutes on a phone: search, filter, open, leave.
4. The page and the dataset tell the same story. If the numbers disagree, the
   page is wrong.
5. Quiet chrome, loud data.

## Accessibility & Inclusion

- WCAG AA contrast, full keyboard reach, visible focus, 44 px touch targets,
  reduced motion respected.
- Works at 360 px and on slow mobile data, with no layout shift after the data
  arrives.
