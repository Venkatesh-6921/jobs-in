"""Run every source, enrich, deduplicate, and hand back one clean list."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .dedupe import merge, sort_key
from .enrich import enrich
from .fetch import Fetcher
from .models import Job, RawJob, from_raw
from .parse import is_expired
from .states import detect as detect_state
from .sources import Source


@dataclass
class SourceReport:
    name: str
    fetched: int = 0
    rejected: int = 0
    error: str = ""


@dataclass
class RunReport:
    started: float = field(default_factory=time.time)
    elapsed: float = 0.0
    sources: list[SourceReport] = field(default_factory=list)
    fetched: int = 0
    dropped_expired: int = 0
    duplicates_merged: int = 0
    enriched: int = 0
    kept: int = 0
    with_deadline: int = 0

    @property
    def coverage_pct(self) -> float:
        return round(self.with_deadline / self.kept * 100, 1) if self.kept else 0.0

    def summary(self) -> dict:
        return {
            "fetched": self.fetched,
            "kept": self.kept,
            "duplicates_merged": self.duplicates_merged,
            "dropped_expired": self.dropped_expired,
            "sources": {s.name: s.fetched for s in self.sources},
            "source_errors": {s.name: s.error for s in self.sources if s.error},
            "elapsed_seconds": round(self.elapsed, 1),
        }


def _needs_page(job: Job, raw: RawJob) -> bool:
    """Only spend a request when the record is actually missing something."""
    return raw.url != "" and (job.last_date is None or job.vacancies is None)


def collect(
    sources: list[Source],
    *,
    limit: int = 200,
    enrich_pages: bool = True,
    detail_workers: int = 6,
    state_path: Path | None = None,
    today: date | None = None,
    max_age_days: int = 30,
    verbose: bool = False,
) -> tuple[list[Job], RunReport]:
    """Collect, enrich and deduplicate. Returns (jobs, report)."""
    today = today or date.today()
    report = RunReport()
    seen = _load_state(state_path)

    with Fetcher() as fetcher:
        # --- 1. listings --------------------------------------------------
        raw_rows: list[RawJob] = []
        for source in sources:
            entry = SourceReport(name=source.name)
            try:
                rows = source.fetch(fetcher, limit=limit)
                entry.fetched = len(rows)
                entry.rejected = source.rejected
                if source.error:
                    entry.error = source.error
                raw_rows.extend(rows)
            except Exception as exc:  # noqa: BLE001 - one source must not stop the run
                entry.error = f"{type(exc).__name__}: {exc}"
            report.sources.append(entry)
            if verbose:
                print(f"  {source.name:<16} {entry.fetched:>4} rows  rejected={entry.rejected}")

        report.fetched = len(raw_rows)

        # --- 2. promote to Job --------------------------------------------
        jobs: list[Job] = []
        for raw in raw_rows:
            job = from_raw(raw, first_seen=seen.get(raw.title), updated=today)
            jobs.append(job)

        # --- 3. read each vacancy's own page ------------------------------
        if enrich_pages:
            targets = [(j, r) for j, r in zip(jobs, raw_rows) if _needs_page(j, r)]
            if targets:
                with ThreadPoolExecutor(max_workers=detail_workers) as pool:
                    futures = {pool.submit(enrich, j, r, fetcher): j for j, r in targets}
                    for future in as_completed(futures):
                        try:
                            future.result()
                            report.enriched += 1
                        except Exception:  # noqa: BLE001 - enrichment is best effort
                            continue

        # --- 4. drop expired ----------------------------------------------
        live: list[Job] = []
        for job in jobs:
            if is_expired(job.last_date, today, max_age_days, job.first_seen):
                report.dropped_expired += 1
                continue
            live.append(job)

        # --- 5. place each vacancy in a state -----------------------------
        # Uses the title and employer only, never the page body: a national post
        # lists every state in its text.
        for job in live:
            if job.state and job.state != "All India":
                continue
            name, code = detect_state(f"{job.title} {job.organization}")
            job.state = name
            job.state_code = code

        # --- 6. merge duplicates ------------------------------------------
        live, merged = merge(live)
        report.duplicates_merged = merged

        live.sort(key=sort_key)

        report.kept = len(live)
        report.with_deadline = sum(1 for j in live if j.last_date is not None)
        report.elapsed = time.time() - report.started

        return live, report


def _load_state(path: Path | None) -> dict[str, str]:
    if path is None or not path.exists():
        return {}
    try:
        data = Path(path).read_text(encoding="utf-8")
        return json.loads(data) if data.strip() else {}
    except (ValueError, OSError):
        return {}


def save_state(path: Path | None, jobs: list[Job]) -> None:
    """Remember what we have seen, so undated jobs can age out later."""
    if path is None:
        return
    try:
        payload = {j.title: (j.first_seen or date.today()).isoformat() for j in jobs}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=0), encoding="utf-8")
    except OSError:
        pass

