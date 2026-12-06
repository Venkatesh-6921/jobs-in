"""Rewrite the README's coverage block from the committed dataset.

The README states its own coverage on purpose: if a source breaks, the number
drops in the next commit instead of quietly rotting. Hand-editing that table
every day would defeat the point, so the daily refresh rewrites it here.

Run from the repository root:

    python scripts/update_readme.py
"""

from __future__ import annotations

import json
from pathlib import Path

BEGIN = "<!-- stats:start -->"
END = "<!-- stats:end -->"

AGGREGATORS = ("sarkariresult", "freejobalert", "govtjobguru", "govtjobguru.in")


def _direct_links(jobs: list[dict]) -> int:
    """Rows whose apply link is a recruiter, not another aggregator page."""
    count = 0
    for job in jobs:
        url = job.get("apply_url") or ""
        if url and not any(name in url for name in AGGREGATORS):
            count += 1
    return count


def render(jobs: list[dict], meta: dict) -> str:
    """The markdown block, between the markers."""
    total = len(jobs)
    dated = sum(1 for j in jobs if j.get("last_date"))
    counted = sum(1 for j in jobs if j.get("vacancies"))
    direct = _direct_links(jobs)

    rows = [
        ("Live vacancies", f"**{total}**"),
        ("With a closing date", f"**{dated}** ({meta.get('closing_date_coverage_pct', 0)}%)"),
        ("With a vacancy count", f"**{counted}**"),
        ("With a direct recruiter link", f"**{direct}**"),
        ("Duplicates merged", f"**{meta.get('duplicates_merged', 0)}**"),
        ("Expired rows dropped", f"**{meta.get('dropped_expired', 0)}**"),
    ]

    # Per-source counts, so a source that goes quiet is visible here and not only
    # in latest.json. A run header that hides this is how a dataset rots.
    sources = meta.get("sources") or {}
    if sources:
        reached = ", ".join(f"{name} {count}" for name, count in sorted(sources.items()))
        rows.append(("Sources reached", reached))

    lines = [
        BEGIN,
        "| | |",
        "| --- | --- |",
        *(f"| {label} | {value} |" for label, value in rows),
        "",
        f"Last refreshed: `{meta.get('generated', '')}`",
        END,
    ]
    return "\n".join(lines)


def replace_block(text: str, block: str) -> str:
    """Swap the block in, or append it when the markers are missing."""
    start = text.find(BEGIN)
    end = text.find(END)
    if start == -1 or end == -1 or end < start:
        return f"{text.rstrip()}\n\n{block}\n"
    return text[:start] + block + text[end + len(END):]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    readme_path = root / "README.md"
    data_path = root / "data" / "jobs.json"

    if not readme_path.exists() or not data_path.exists():
        print("nothing to update")
        return 1

    payload = json.loads(data_path.read_text(encoding="utf-8"))
    jobs = payload.get("jobs", [])
    meta = payload.get("meta", {})

    readme = readme_path.read_text(encoding="utf-8")
    updated = replace_block(readme, render(jobs, meta))

    if updated != readme:
        readme_path.write_text(updated, encoding="utf-8")
        print(f"README coverage block updated: {len(jobs)} jobs")
    else:
        print("README already current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
