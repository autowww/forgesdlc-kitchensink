"""Studio UX implement job envelope — handoff between analysis and implement workcells."""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

JOB_SCHEMA = "forge.studio_ux_implement_job.v1"
RESULT_SCHEMA = "forge.studio_ux_implement_result.v1"
DEFAULT_MODEL = "composer-2.5"
DEFAULT_TRUNCATE = int(os.environ.get("STUDIO_UX_IMPLEMENT_BODY_MAX_CHARS", "8000"))
FORGEADMIN_MENTION = "@forgeadmin:matrix.forgedc.net"

_IMPLEMENT_DONE_RE = re.compile(
    r"IMPLEMENT\s+DONE",
    re.IGNORECASE,
)
_IMPLEMENT_QUESTION_RE = re.compile(
    r"IMPLEMENT\?",
    re.IGNORECASE,
)
_JOB_SCHEMA_RE = re.compile(
    r'"schema"\s*:\s*"forge\.studio_ux_implement_job\.v1"',
    re.IGNORECASE,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def truncate_text(text: str, *, max_chars: int = DEFAULT_TRUNCATE) -> tuple[str, bool]:
    body = (text or "").strip()
    if len(body) <= max_chars:
        return body, False
    notice = f"\n\n… _(truncated at {max_chars} chars — full plan on disk)_"
    keep = max(0, max_chars - len(notice))
    return body[:keep].rstrip() + notice, True


def make_job_id(*, consumer_id: str, page_slug: str, iteration: int, rank: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", page_slug.lower()).strip("-") or "page"
    return f"sux-job-{consumer_id}-{slug}-i{iteration:03d}-r{rank}"


def build_implement_job(
    *,
    forge_run_id: str,
    consumer_id: str,
    campaign_id: str,
    page_slug: str,
    iteration: int,
    rank: int,
    total: int,
    repo_root: str | Path,
    cycle_dir: str | Path,
    plan_path: str | Path,
    plan_source: str = "",
    model: str = DEFAULT_MODEL,
    approved_ranks: list[int] | None = None,
    thread_event_id: str | None = None,
    mode: str = "paper",
    mention_operator: bool = False,
    job_id: str | None = None,
    ux_lane: str | None = None,
) -> dict[str, Any]:
    return {
        "schema": JOB_SCHEMA,
        "job_id": job_id or make_job_id(
            consumer_id=consumer_id, page_slug=page_slug, iteration=iteration, rank=rank
        ),
        "forge_run_id": forge_run_id,
        "consumer_id": consumer_id,
        "campaign_id": campaign_id,
        "page_slug": page_slug,
        "iteration": iteration,
        "rank": rank,
        "total": total,
        "repo_root": str(Path(repo_root).resolve()),
        "cycle_dir": str(Path(cycle_dir).resolve()),
        "plan_path": str(Path(plan_path).resolve()),
        "plan_source": plan_source,
        "model": model or DEFAULT_MODEL,
        "approved_ranks": approved_ranks or [],
        "thread_event_id": thread_event_id,
        "posted_at": utc_now(),
        "mode": mode,
        "mention_operator": mention_operator,
        "ux_lane": ux_lane,
    }


def write_implement_job(cycle_dir: Path, job: dict[str, Any]) -> Path:
    path = Path(cycle_dir) / "implement-job.json"
    path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
    return path


def load_implement_job(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != JOB_SCHEMA:
        raise ValueError(f"expected {JOB_SCHEMA}, got {data.get('schema')}")
    return data


def write_implement_result(cycle_dir: Path, result: dict[str, Any], *, rank: int | None = None) -> Path:
    payload = dict(result)
    payload.setdefault("schema", RESULT_SCHEMA)
    payload.setdefault("completed_at", utc_now())
    path = cycle_dir / "implement-result.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if rank is None:
        job_match = re.search(r"-r(\d+)$", str(payload.get("job_id", "")))
        if job_match:
            rank = int(job_match.group(1))
    if rank is not None and rank > 0:
        rank_path = cycle_dir / f"implement-result-r{rank:02d}.json"
        rank_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_implement_result(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != RESULT_SCHEMA:
        raise ValueError(f"expected {RESULT_SCHEMA}, got {data.get('schema')}")
    return data


def build_implement_result(
    *,
    job_id: str,
    status: str,
    gates_passed: bool = False,
    scores: dict[str, Any] | None = None,
    gates: dict[str, Any] | None = None,
    cursor_applied: bool = False,
    agent_log_path: str = "",
    summary: str = "",
    operator_reply: str = "",
    source: str = "worker",
) -> dict[str, Any]:
    return {
        "schema": RESULT_SCHEMA,
        "job_id": job_id,
        "status": status,
        "completed_at": utc_now(),
        "gates_passed": gates_passed,
        "scores": scores or {},
        "gates": gates or {},
        "cursor_applied": cursor_applied,
        "agent_log_path": agent_log_path,
        "summary": summary,
        "operator_reply": operator_reply,
        "source": source,
    }


def parse_implement_operator_command(text: str) -> dict[str, Any] | None:
    """Parse HITL replies for implement handoff — not generic chat."""
    body = (text or "").strip()
    if not body:
        return None
    lower = body.lower()
    if _IMPLEMENT_DONE_RE.search(body) or _IMPLEMENT_QUESTION_RE.search(body):
        return None
    if re.search(r"\b(abort|cancel)\b", lower):
        return {"command": "abort"}
    if re.search(r"\bhold\b", lower):
        return {"command": "hold"}
    if re.search(r"\bretry\b", lower):
        return {"command": "retry"}
    if re.fullmatch(r"implement", lower):
        return {"command": "implement"}
    return None


def parse_implement_done_notice(text: str) -> dict[str, Any] | None:
    """Parse IMPLEMENT DONE bot notices — must not match IMPLEMENT?."""
    body = (text or "").strip()
    if not body or _IMPLEMENT_QUESTION_RE.search(body):
        return None
    if not _IMPLEMENT_DONE_RE.search(body):
        return None
    lower = body.lower()
    status = "failed"
    if " pass" in lower or lower.endswith("pass"):
        status = "succeeded"
    job_match = re.search(r"job_id[`:\s]+([a-z0-9._-]+)", body, re.IGNORECASE)
    return {
        "event": "implement_done",
        "status": status,
        "job_id": job_match.group(1) if job_match else "",
    }


def extract_job_from_message(text: str) -> dict[str, Any] | None:
    """Extract implement job JSON from an IMPLEMENT? message body."""
    body = (text or "").strip()
    if not body or not _JOB_SCHEMA_RE.search(body):
        return None
    if _IMPLEMENT_DONE_RE.match(body):
        return None
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", body, re.DOTALL | re.IGNORECASE)
    raw = fence.group(1) if fence else None
    if raw is None:
        start = body.find("{")
        end = body.rfind("}")
        if start >= 0 and end > start:
            raw = body[start : end + 1]
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if data.get("schema") != JOB_SCHEMA:
        return None
    return data


def job_json_fence(job: dict[str, Any]) -> str:
    return "```json\n" + json.dumps(job, indent=2) + "\n```"


def read_plan_excerpt(plan_path: Path, *, max_chars: int = DEFAULT_TRUNCATE) -> str:
    if not plan_path.is_file():
        return ""
    return truncate_text(plan_path.read_text(encoding="utf-8"), max_chars=max_chars)[0]
