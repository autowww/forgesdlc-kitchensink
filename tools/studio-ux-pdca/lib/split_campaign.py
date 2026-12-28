#!/usr/bin/env python3
"""Helpers for split Studio UX campaigns (analysis → implement → finalize)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]


def _manifest_page_slugs(campaign_dir: Path) -> list[str]:
    snap = campaign_dir / "manifest-snapshot.yaml"
    if yaml is None or not snap.is_file():
        return []
    data = yaml.safe_load(snap.read_text(encoding="utf-8")) or {}
    return [str(p.get("slug")) for p in data.get("pages") or [] if p.get("slug")]


def collect_implement_jobs(
    campaign_dir: Path,
    *,
    rank: int | None = None,
    manifest_path: Path | None = None,
) -> list[Path]:
    """Return implement-job paths in manifest page order."""
    pages_root = campaign_dir / "pages"
    if not pages_root.is_dir():
        return []
    page_dirs = {p.name: p for p in pages_root.iterdir() if p.is_dir()}
    slug_order = _manifest_page_slugs(campaign_dir)
    if manifest_path and manifest_path.is_file() and yaml is not None:
        data = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
        slug_order = [str(p.get("slug")) for p in data.get("pages") or [] if p.get("slug")]
    extra = sorted(set(page_dirs) - set(slug_order))
    ordered_slugs = [s for s in slug_order if s in page_dirs] + extra

    jobs: list[Path] = []
    for slug in ordered_slugs:
        page_dir = page_dirs[slug]
        for iter_dir in sorted(page_dir.glob("iter-*")):
            if rank is not None:
                candidate = iter_dir / f"implement-job-r{rank:02d}.json"
                if candidate.is_file():
                    jobs.append(candidate)
            else:
                jobs.extend(sorted(iter_dir.glob("implement-job-r*.json")))
    return jobs


def _result_path_for_job(job_path: Path) -> Path:
    try:
        job = json.loads(job_path.read_text(encoding="utf-8"))
        rank = int(job.get("rank", 0))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        rank = 0
    if rank > 0:
        per_rank = job_path.parent / f"implement-result-r{rank:02d}.json"
        if per_rank.is_file():
            return per_rank
    return job_path.parent / "implement-result.json"


def scan_implement_results(campaign_dir: Path) -> dict[str, int]:
    implemented = 0
    passed = 0
    failed = 0
    seen_jobs: set[str] = set()
    for job_path in collect_implement_jobs(campaign_dir, rank=None):
        key = str(job_path)
        if key in seen_jobs:
            continue
        seen_jobs.add(key)
        result_path = _result_path_for_job(job_path)
        if not result_path.is_file():
            continue
        try:
            data = json.loads(result_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if data.get("status") in {"succeeded", "failed", "skipped"}:
            implemented += 1
        if data.get("gates_passed"):
            passed += 1
        elif data.get("status") == "failed":
            failed += 1
    return {"implemented": implemented, "passed": passed, "failed": failed}


def count_unimplemented_jobs(campaign_dir: Path) -> dict[str, int]:
    jobs = collect_implement_jobs(campaign_dir, rank=None)
    total = len(jobs)
    pending = 0
    for job_path in jobs:
        result_path = _result_path_for_job(job_path)
        if not result_path.is_file():
            pending += 1
            continue
        try:
            data = json.loads(result_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pending += 1
            continue
        if data.get("status") not in {"succeeded", "failed", "skipped"}:
            pending += 1
    return {"jobs_total": total, "jobs_unimplemented": pending}


def page_all_ranks_passed(cycle_dir: Path) -> bool:
    jobs = sorted(cycle_dir.glob("implement-job-r*.json"))
    if not jobs:
        return False
    for job_path in jobs:
        result_path = _result_path_for_job(job_path)
        if not result_path.is_file():
            return False
        try:
            data = json.loads(result_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        if not data.get("gates_passed"):
            return False
    return True


def load_campaign_summary(campaign_dir: Path) -> dict[str, Any]:
    summary_path = campaign_dir / "campaign-summary.json"
    if not summary_path.is_file():
        return {}
    try:
        data = json.loads(summary_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def update_campaign_summary(campaign_dir: Path, patch: dict[str, Any]) -> dict[str, Any]:
    from datetime import datetime, timezone

    data = load_campaign_summary(campaign_dir)
    data.update(patch)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    summary_path = campaign_dir / "campaign-summary.json"
    summary_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data
