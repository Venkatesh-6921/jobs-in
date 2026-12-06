"""Command line entry point.

One command, one output. No daemon, no server, no installer — deliberately.
"""

from __future__ import annotations

import argparse
import json as jsonlib
import sys
from datetime import date
from pathlib import Path

from .export import write_all
from .pipeline import collect, save_state
from .sources import select, source_names


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jobs-in",
        description="Live Indian government jobs as one dataset or one table.",
    )
    parser.add_argument("--json", action="store_true", help="print jobs as JSON")
    parser.add_argument("--csv", action="store_true", help="print jobs as CSV")
    parser.add_argument("--out", help="write the dataset into this directory")
    parser.add_argument("--limit", type=int, default=200, help="max rows per source")
    parser.add_argument("--state", help="path to the first-seen memory file")
    parser.add_argument("--days", type=int, default=30, help="retire undated jobs older than this")
    parser.add_argument("--source", help="'all' or a comma-separated list (see --sources)")
    parser.add_argument("--sources", action="store_true", help="list sources and exit")
    parser.add_argument("--no-detail", action="store_true", help="skip detail pages (fast, no deadlines)")
    parser.add_argument("--verbose", action="store_true", help="one line per source")
    return parser


def _print_table(jobs: list) -> None:
    if not jobs:
        print("No live jobs found.")
        return

    rows = []
    for job in jobs:
        rows.append((
            job.last_date.isoformat() if job.last_date else "-",
            str(job.vacancies) if job.vacancies else "-",
            job.state,
            job.title[:64],
        ))

    widths = [max(len(str(r[i])) for r in rows + [("deadline", "vac", "state", "title")]) for i in range(4)]
    header = ("deadline", "vac", "state", "title")
    print(f"{header[0]:<{widths[0]}}  {header[1]:>{widths[1]}}  {header[2]:<{widths[2]}}  {header[3]}")
    print("-" * (sum(widths) + 8))
    for r in rows:
        print(f"{r[0]:<{widths[0]}}  {r[1]:>{widths[1]}}  {r[2]:<{widths[2]}}  {r[3]}")
    print()
    print(f"{len(rows)} live jobs")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.sources:
        for name in source_names():
            print(name)
        return 0

    try:
        sources = select(args.source)
    except ValueError as exc:
        parser.error(str(exc))
        return 2

    if not sources:
        print("No sources selected.", file=sys.stderr)
        return 2

    jobs, report = collect(
        sources,
        limit=args.limit,
        enrich_pages=not args.no_detail,
        state_path=Path(args.state) if args.state else None,
        verbose=args.verbose,
    )

    if args.out:
        header = write_all(jobs, Path(args.out), report.summary())
        save_state(Path(args.out) / ".state.json", jobs)
        print(f"wrote {args.out}/jobs.json, jobs.csv, latest.json", file=sys.stderr)
        print(f"coverage {header['closing_date_coverage_pct']}%", file=sys.stderr)
        return 0

    if args.json:
        print(jsonlib.dumps([j.to_dict() for j in jobs], ensure_ascii=False, indent=1))
        return 0

    if args.csv:
        import csv
        import io

        from .export import CSV_COLUMNS

        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for job in jobs:
            writer.writerow(job.to_dict())
        sys.stdout.write(buf.getvalue())
        return 0

    _print_table(jobs)
    print(f"closing dates: {report.with_deadline}/{report.kept} ({report.coverage_pct}%)"
          f"  ·  merged {report.duplicates_merged} duplicates"
          f"  ·  {report.elapsed:.1f}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
