"""One gate for jobs-in: the test suite plus a sanity check of the dataset.

Run from the repository root:

    python scripts/check.py

Exits non-zero if a test fails or the committed data disagrees with its own
metadata. Network scrapers are not exercised here; the tests cover parsing.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "jobs.json"
REQUIRED = ("id", "title", "source", "state", "last_date")


def run_tests() -> bool:
    print("tests", flush=True)
    result = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT)
    return result.returncode == 0


def check_dataset() -> list[str]:
    print("\ndataset", flush=True)
    problems: list[str] = []
    try:
        payload = json.loads(DATA.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"cannot read {DATA.relative_to(ROOT)}: {error}"]

    jobs = payload.get("jobs", [])
    meta = payload.get("meta", {})

    if meta.get("count") != len(jobs):
        problems.append(f"meta.count is {meta.get('count')}, but there are {len(jobs)} jobs")

    ids = [job.get("id") for job in jobs]
    duplicates = [job_id for job_id, count in Counter(ids).items() if count > 1]
    if duplicates:
        problems.append(f"{len(duplicates)} duplicate id(s), first: {duplicates[0]}")

    for job in jobs:
        missing = [key for key in REQUIRED if key not in job]
        if missing:
            problems.append(f"job {job.get('id', '?')} is missing {', '.join(missing)}")
            break

    dated = sum(1 for job in jobs if job.get("last_date"))
    if meta.get("with_closing_date") != dated:
        problems.append(
            f"meta.with_closing_date is {meta.get('with_closing_date')}, but {dated} jobs are dated"
        )

    sources = Counter(job.get("source") for job in jobs)
    declared = meta.get("sources", {})
    unknown = sorted(set(sources) - set(declared))
    if unknown:
        problems.append(f"jobs name source(s) not in meta: {', '.join(unknown)}")
    if sum(declared.values()) != meta.get("fetched"):
        problems.append(
            f"meta.sources sums to {sum(declared.values())}, but meta.fetched is {meta.get('fetched')}"
        )
    if meta.get("kept") != len(jobs):
        problems.append(f"meta.kept is {meta.get('kept')}, but there are {len(jobs)} jobs")

    if problems:
        for problem in problems:
            print(f"  FAIL  {problem}")
    else:
        coverage = (dated / len(jobs) * 100) if jobs else 0
        print(
            f"  PASS  {len(jobs)} jobs · {dated} dated ({coverage:.1f}%) · "
            f"{len(sources)} source(s) · {meta.get('duplicates_merged', 0)} merged"
        )
    return problems


def main() -> int:
    print("jobs-in check\n", flush=True)
    tests_ok = run_tests()
    problems = check_dataset()
    ok = tests_ok and not problems
    print(f"\n{'PASS' if ok else 'FAIL'}  {'all checks passed' if ok else 'see above'}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
