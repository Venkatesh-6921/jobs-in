# Design

<!-- impeccable:design-schema 1 -->

## Surface

`index.html` — the public web index for jobs-in. Mode: **Operate**. The visitor
is completing a task, not being sold to. Ambition shows as precision, density
and one authored data moment, never as a marketing hero.

## World

**The employment gazette.** The printed notice sheet: cream stock, black ink,
ruled columns, a date line, an issue number. It is the actual object this data
would live on in a government office, and it is the opposite of the blue-gradient
"sarkari portal" that the category defaults to.

Materials: paper, ink, one vermillion seal. No texture, no grain, no torn edges,
no wax, no emblem. Flat colour and hairlines only. The world supplies the
structure (masthead, dateline, ledger rules, tabular figures), not decoration.

Anti-reference: the Indian government-portal look — royal blue, tricolour
gradients, Ashoka emblem, beveled buttons, marquee tickers, stock photos of
graduates.

## Character

exact · calm · a little official

## Palette

| Token | Value | Role |
| --- | --- | --- |
| `--paper` | `#F4F1E8` | page |
| `--paper-2` | `#FAF8F2` | raised surface, panel |
| `--paper-3` | `#E8E4D8` | hover, active row |
| `--ink` | `#191710` | primary text, rules at low alpha |
| `--ink-2` | `#4A4438` | secondary text |
| `--ink-3` | `#6B6456` | meta only, never body |
| `--rule` | `rgba(25, 23, 16, 0.16)` | hairlines |
| `--seal` | `#B23A20` | one accent: urgency, active filter, primary action |
| `--seal-dark` | `#8C2C17` | pressed |
| `--seal-wash` | `#F2E0D8` | selected day, urgency tint |

The accent spends itself on: deadlines under seven days, the selected day in the
rail, the one primary button in the panel, and the active filter. Nowhere else.
No gradients, no glows, no coloured shadows.

## Type

- **Newsreader** (400/500, opsz 6–72, italic 400) — the wordmark, the page
  headline and the vacancy title in the panel. Display only, never labels.
- **Libre Franklin** (400/500/600) — all interface text. A newspaper grotesque
  for a newspaper page; the colder cousin of Instrument Sans, which was the
  reflex choice and read as a product UI rather than a printed notice.
- **IBM Plex Mono** (400/500) — dates, counts, issue numbers, the terminal.
  Justified because these are data and measurement, not a "technical" costume.

Scale: 56/1.05 headline desktop, 38/1.1 mobile; 17/1.55 standfirst; 16/1.4 row
title; 13/1.4 meta; 12/1.35 data labels. Weights 400 and 500; 600 only for the
wordmark. Tracking 0 below 16 px, −0.02em on the headline.

## Layout

- Content column 1180 px, page gutter 24 px (16 px at 360 px).
- Topbar 56 px; a double rule below it (1 px, 3 px gap, 1 px).
- Masthead: asymmetric 7/5 split. Headline left on its own baseline; standfirst
  and search right, bottom-aligned. 64 px below the rule, 48 px above the rail.
- Deadline rail: 14 day-columns, one chart, 112 px tall. It is the only place
  with saturated colour.
- Controls: one row, 48 px, hairline above and below. Search lives in the
  masthead, not here.
- List: one column, 72 px rows, hairline separators, no cards, no radius. A
  vertical ledger rule separates the deadline margin from the row body.
- Developer block: a framed terminal, 720 px max, the only "window" on the page.
- Footer: three columns of plain text, 13 px.

## Signature

**The deadline margin.** A continuous vertical hairline runs down the list at
the date column, like the ruled margin of a ledger. Every closing date sits hard
against it in mono, right-aligned. When a post closes within seven days the date
turns vermillion and is preceded by a 4 px square. The rule is structural, present
on every row, and never used as decoration anywhere else.

## Motion

One authored moment: the deadline rail's bars grow from the baseline once, on
first paint (420 ms, `cubic-bezier(0.23, 1, 0.32, 1)`, 18 ms stagger). Everything
else is functional:

- hover/press 120–160 ms, colour and transform only;
- the vacancy panel enters from the right (280 ms, `cubic-bezier(0.32, 0.72, 0, 1)`)
  and leaves the same way; bottom sheet under 720 px;
- no parallax, no scroll reveals, no pulsing, no looping.

`prefers-reduced-motion: reduce` removes all of it, including the bar growth.

## States

- **Loading** — the page frame is present; counts read `–`; a 2 px vermillion
  hairline breathes under the result heading beside "Reading the dataset…".
  No skeleton cards, no travelling progress bar.
- **Error** — names the failure per URL tried, offers Retry and the raw JSON.
  Never renders stale or invented rows.
- **Empty** — "No vacancies match those filters." with one Clear filters button.
- **Stale** — if `generated` is more than 36 hours old, the dateline says so and
  links to the Actions runs.
- **Partial sources** — the footer names each source's row count, including a
  zero, and `source_errors` is printed verbatim.

## Copy rules

Sentence case. No exclamation marks. No eyebrow above a heading. Buttons name
their action ("Clear filters", "Copy JSON", "Open vacancy page"). A blank field
renders as an en dash with a title explaining it was not published, never as a
guess. Functional text never goes below 11 px.

## Deliberate exceptions

The `impeccable` detector flags the paper palette as the cream/beige default. It
is waived for `index.html` and `web/og.html` only, in `.impeccable/config.json`:
the page is a printed employment notice, so the stock is the subject, and the
choice was made in this document before the build, not reached for by reflex.
