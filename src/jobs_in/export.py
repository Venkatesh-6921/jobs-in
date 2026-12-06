"""Write the dataset.

Two files, both meant to be fetched by a stranger with one request:

    data/jobs.json    every live job, with a run header
    data/jobs.csv     the same rows, for spreadsheets
    data/latest.json  the run summary, so the README can state its own coverage

The coverage number is published on purpose. Most scrapers hide their failure
rate; stating it, and letting it drop visibly when a source breaks, is what makes
the dataset trustworthy.
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from .models import Job

CSV_COLUMNS = [
    "id", "title", "organization", "state", "state_code", "vacancies",
    "qualification", "last_date", "apply_url", "notice_url", "source",
    "first_seen", "updated", "description",
]


def _run_header(jobs: list[Job], report: dict) -> dict:
    with_date = sum(1 for j in jobs if j.last_date is not None)
    pct = round(with_date / len(jobs) * 100, 1) if jobs else 0.0
    return {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(jobs),
        "with_closing_date": with_date,
        "closing_date_coverage_pct": pct,
        **report,
    }


def write_all(jobs: list[Job], out_dir: Path, report: dict | None = None) -> dict:
    """Write jobs.json, jobs.csv and latest.json. Returns the run summary."""
    out_dir.mkdir(parents=True, exist_ok=True)
    report = report or {}
    header = _run_header(jobs, report)

    payload = {
        "meta": header,
        "jobs": [job.to_dict() for job in jobs],
    }
    (out_dir / "jobs.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    with (out_dir / "jobs.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for job in jobs:
            writer.writerow(job.to_dict())

    (out_dir / "latest.json").write_text(
        json.dumps(header, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    return header
