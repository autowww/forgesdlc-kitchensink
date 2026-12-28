"""Operator-facing Matrix/Element message builders for Studio UX PDCA.

Keep forge-agents `forge_studio_ux_notify.messages` aligned when changing formats.
"""

from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path
from typing import Any

from suggestion_phases import classify_ux_lane

FORGEADMIN_MENTION = "@forgeadmin:matrix.forgedc.net"

WORKCELL_UX_IMPROVER = "ux_improver"
WORKCELL_UX_ANALYZER = "ux_analyzer"
WORKCELL_IMPLEMENTATION = "implementation_worker"
WORKCELL_ORCHESTRATOR = "studio_ux_orchestrator"


def element_workcell_personas_enabled() -> bool:
    """Prefix Matrix bodies with workcell persona (visible bus for human operators)."""
    return os.environ.get("STUDIO_UX_ELEMENT_WORKCELL_PERSONA", "1") == "1"


def actor_label(consumer_id: str, workcell: str | None = None) -> str:
    if workcell and element_workcell_personas_enabled():
        return f"{workcell} · {consumer_id}"
    return consumer_id


def message_head(consumer_id: str, label: str, *, workcell: str | None = None) -> str:
    return f"**[{actor_label(consumer_id, workcell)}] {label}**"


def build_handoff_message(
    *,
    consumer_id: str,
    from_workcell: str,
    to_workcell: str,
    campaign_id: str,
    ref: str,
    detail: str = "",
    files: list[tuple[str, Path | str]] | None = None,
) -> str:
    lines = [
        message_head(consumer_id, "HANDOFF", workcell=from_workcell),
        f"To: `{to_workcell}`",
        f"Ref: `{ref}`",
    ]
    if detail:
        lines.append(detail)
    if files:
        lines.append("Files:")
        for label, raw in files:
            path = Path(raw).expanduser().resolve()
            lines.append(f"- {label}: `{path}`")
    if campaign_id:
        lines.append(f"Campaign: `{campaign_id}`")
    return "\n".join(lines)


def build_handoff_ack_message(
    *,
    consumer_id: str,
    workcell: str,
    ref: str,
    detail: str = "",
    files: list[tuple[str, Path | str]] | None = None,
) -> str:
    lines = [
        message_head(consumer_id, "ACK HANDOFF", workcell=workcell),
        f"Ref: `{ref}`",
    ]
    if detail:
        lines.append(detail)
    if files:
        lines.append("Files:")
        for label, raw in files:
            path = Path(raw).expanduser().resolve()
            lines.append(f"- {label}: `{path}`")
    return "\n".join(lines)


def element_operator_mode_enabled(*, split_mode: bool | None = None) -> bool:
    """Product-oriented Element copy; default on for split campaigns."""
    explicit = os.environ.get("STUDIO_UX_ELEMENT_OPERATOR_MODE")
    if explicit is not None:
        return explicit == "1"
    if split_mode is not None:
        return split_mode
    return os.environ.get("FM_STUDIO_UX_SPLIT_MODE") == "1"


def element_include_job_json() -> bool:
    return os.environ.get("STUDIO_UX_ELEMENT_INCLUDE_JOB_JSON") == "1"


def _trim_line(text: str, max_len: int = 120) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1].rstrip() + "…"
    return cleaned


def scope_title_from_plan(plan_path: Path) -> str:
    if not plan_path.is_file():
        return ""
    text = plan_path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"Implement \*\*only\*\* this ranked change: \*\*(.+?)\*\*", text)
    return match.group(1).strip() if match else ""


def pdca_section_bullets(pdca_path: Path | None, section: str) -> list[str]:
    """Extract bullet lines from a PDCA prompt section (e.g. Do, Plan)."""
    if not pdca_path or not pdca_path.is_file():
        return []
    text = pdca_path.read_text(encoding="utf-8", errors="replace")
    match = re.search(
        rf"^##\s+{re.escape(section)}\s*$(.*?)(?=^##\s|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if not match:
        return []
    items: list[str] = []
    for line in match.group(1).splitlines():
        cleaned = re.sub(r"^[-*]\s+", "", line.strip())
        if cleaned:
            items.append(cleaned)
    return items


def improvement_look_for_hint(do_items: list[str]) -> str:
    """One-line hint for what to look for in the before/after compare image."""
    for item in do_items:
        rename = re.search(
            r"Rename\s+['\"]([^'\"]+)['\"]\s+to\s+.+?['\"]([^'\"]+)['\"]",
            item,
            re.IGNORECASE,
        )
        if rename:
            return f"**{rename.group(1).strip()}** → **{rename.group(2).strip()}** (red=before · green=after)"
        rename_loose = re.search(
            r"Rename\s+['\"]?(.+?)['\"]?\s+to\s+(.+?)(?:\.|;|$)",
            item,
            re.IGNORECASE,
        )
        if rename_loose:
            before_label = rename_loose.group(1).strip().strip("'\"")
            after_label = rename_loose.group(2).strip().strip("'\"")
            after_label = re.sub(r"^a\s+.+?\s+['\"]([^'\"]+)['\"].*$", r"\1", after_label, flags=re.I)
            return f"**{before_label}** → **{after_label}** (red=before · green=after)"
    if do_items:
        return f"{_trim_line(do_items[0], 100)} (red=before · green=after)"
    return "red tint = before · green tint = after on changed pixels"


def build_improvement_essence(
    *,
    scope_title: str = "",
    pdca_path: Path | None = None,
    max_do_items: int = 3,
) -> str:
    """Human-readable summary of what the implement rank changed."""
    title = (scope_title or scope_title_from_plan(pdca_path) if pdca_path else "").strip()
    do_items = pdca_section_bullets(pdca_path, "Do")
    lines: list[str] = []
    if title:
        lines.append(f"**Improvement:** {title}")
    if do_items:
        lines.append("**What changed:**")
        for item in do_items[:max_do_items]:
            lines.append(f"- {_trim_line(item, 140)}")
    look_for = improvement_look_for_hint(do_items)
    if look_for:
        lines.append(f"**In the image:** {look_for}")
    return "\n".join(lines)


def implement_essence_path(cycle_dir: Path, *, implement_rank: int | None = None) -> Path:
    if implement_rank is not None:
        return cycle_dir / f"implement-essence-r{implement_rank:02d}.md"
    return cycle_dir / "implement-essence.md"


def write_implement_essence(cycle_dir: Path, essence: str, *, implement_rank: int | None = None) -> Path:
    path = implement_essence_path(cycle_dir, implement_rank=implement_rank)
    path.write_text(essence.strip() + "\n", encoding="utf-8")
    return path


def load_implement_essence(cycle_dir: Path, *, implement_rank: int | None = None) -> str:
    path = implement_essence_path(cycle_dir, implement_rank=implement_rank)
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return ""


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def clean_purpose(raw: str, *, page_title: str = "", fallback: str = "") -> str:
    """Strip markdown headings / wiki dump noise into one operator sentence."""
    text = (raw or "").strip()
    if not text:
        if page_title:
            return f"Review and uplift {page_title}"
        return fallback or "Studio UX PDCA page review"

    lines: list[str] = []
    for line in text.replace("\r\n", "\n").split("\n"):
        cleaned = re.sub(r"^#{1,6}\s*", "", line.strip())
        cleaned = re.sub(r"^\*\*(.+?)\*\*:?\s*", r"\1: ", cleaned)
        cleaned = cleaned.strip(" -*")
        if not cleaned:
            continue
        lower = cleaned.lower()
        if lower in {
            "dual-wiki context",
            "feature ids",
            "wiki context",
            "context",
            "feature index excerpts",
            "expected wiki affordances",
            "(none)",
        }:
            continue
        if lower.startswith("feature id") or lower.startswith("feature index"):
            continue
        if lower.startswith("expected wiki"):
            continue
        if lower.startswith("page:"):
            # Prefer the human title already passed separately.
            continue
        lines.append(cleaned)

    joined = " ".join(lines)
    joined = re.sub(r"\s+", " ", joined).strip()
    if not joined or joined.lower().startswith("dual-wiki"):
        if page_title:
            return f"Review and uplift {page_title}"
        return fallback or "Studio UX PDCA page review"
    if len(joined) > 160:
        joined = joined[:157].rstrip() + "…"
    return joined


def short_cycle_ref(cycle_dir: Path) -> str:
    """Prefer pages/<slug>/iter-NNN over absolute workbench paths."""
    parts = list(cycle_dir.resolve().parts)
    for i, part in enumerate(parts):
        if part == "pages" and i + 2 < len(parts):
            return "/".join(parts[i : i + 3])
    for i, part in enumerate(parts):
        if part == "studio-ux-pdca" and i + 1 < len(parts):
            return "/".join(parts[i + 1 :])
    return cycle_dir.name


def _fmt_score(value: Any) -> str:
    if value is None or value == "?":
        return "?"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    if num == int(num):
        return str(int(num))
    return f"{num:.1f}"


def _gate_flags(gates: dict[str, Any], scores: dict[str, Any]) -> dict[str, bool | None]:
    g = gates.get("gates") if isinstance(gates.get("gates"), dict) else {}
    return {
        "pytest": _tri_state(g.get("pytest_ok"), scores.get("pytest_ok")),
        "playwright": _tri_state(g.get("playwright_ok"), scores.get("playwright_ok")),
        "dual_wiki": _tri_state(g.get("dual_wiki_ok"), scores.get("dual_wiki_ok")),
        "score": _tri_state(g.get("score_ok"), None),
        "deterministic": _tri_state(g.get("deterministic_ok"), scores.get("deterministic_ok")),
        "passed": _tri_state(g.get("passed"), None),
    }


def _tri_state(*values: Any) -> bool | None:
    for value in values:
        if value is True:
            return True
        if value is False:
            return False
    return None


def format_gate_line(gates: dict[str, Any], scores: dict[str, Any] | None = None) -> str:
    scores = scores or {}
    flags = _gate_flags(gates, scores)
    parts: list[str] = []
    for key, label in (
        ("pytest", "pytest"),
        ("playwright", "playwright"),
        ("dual_wiki", "dual-wiki"),
        ("score", "score"),
        ("deterministic", "DET"),
    ):
        state = flags[key]
        if state is True:
            parts.append(f"{label} OK")
        elif state is False:
            parts.append(f"{label} FAIL")
    return " · ".join(parts) if parts else "gates pending"


def verdict_label(gates: dict[str, Any], scores: dict[str, Any] | None = None) -> str:
    scores = scores or {}
    flags = _gate_flags(gates, scores)
    if flags["passed"] is True:
        return "PASS"
    if flags["passed"] is False:
        return "FAIL"
    # No aggregate pass flag — infer from available checks.
    hard = [flags["pytest"], flags["playwright"], flags["dual_wiki"], flags["score"]]
    if any(v is False for v in hard):
        return "FAIL"
    if all(v is True for v in hard if v is not None) and any(v is True for v in hard):
        return "PASS"
    return "SCORE-ONLY"


def score_line(scores: dict[str, Any], gates: dict[str, Any] | None = None) -> str:
    before = _fmt_score((scores.get("before") or {}).get("overall"))
    after = _fmt_score((scores.get("after") or {}).get("overall"))
    try:
        delta = float(after) - float(before)
        delta_s = f"{delta:+.0f}" if delta == int(delta) else f"{delta:+.1f}"
    except (TypeError, ValueError):
        delta_s = "?"

    gate_meta = (gates or {}).get("score_gate") or {}
    thr = gate_meta.get("thresholds") or {}
    need_bits: list[str] = []
    if thr.get("absolute_pass") is not None:
        need_bits.append(f"abs≥{thr['absolute_pass']}")
    if thr.get("improvement_delta") is not None:
        need_bits.append(f"Δ≥{thr['improvement_delta']}")
    need = f" ({', '.join(need_bits)})" if need_bits else ""
    reason = gate_meta.get("reason")
    extra = f" — {reason}" if reason else ""
    return f"{before}→{after} ({delta_s}){need}{extra}"


def _suggestion_items(cycle_dir: Path) -> list[dict[str, Any]]:
    for name in ("prioritized-suggestions.json", "assessment.json"):
        data = load_json(cycle_dir / name)
        raw = data.get("prioritized_suggestions") or data.get("suggestions")
        if isinstance(raw, list) and raw:
            return [s for s in raw if isinstance(s, dict)]
    prompts = sorted((cycle_dir / "pdca-prompts").glob("*.md")) if (cycle_dir / "pdca-prompts").is_dir() else []
    items: list[dict[str, Any]] = []
    for path in prompts[:5]:
        title = path.stem
        text = path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"Implement \*\*only\*\* this ranked change:\s*\*\*(.+?)\*\*", text)
        if m:
            title = m.group(1).strip()
        else:
            m2 = re.search(r"^#\s+(.+)$", text, re.M)
            if m2:
                title = m2.group(1).strip()
        items.append({"title": title, "rank": len(items) + 1})
    return items


def suggestion_bullets(cycle_dir: Path, *, limit: int = 5) -> list[str]:
    items = _suggestion_items(cycle_dir)[:limit]
    bullets: list[str] = []
    for item in items:
        title = str(item.get("title") or "Suggestion").strip()
        axis = item.get("axis")
        uplift = item.get("expected_uplift")
        bits = [title]
        meta = []
        if axis:
            meta.append(str(axis))
        if uplift:
            meta.append(f"uplift={uplift}")
        if meta:
            bits.append(f"({', '.join(meta)})")
        bullets.append(" ".join(bits))
    if bullets:
        return bullets

    # Fallback: first sentence of changes-summary / findings
    summary_path = cycle_dir / "changes-summary.md"
    if summary_path.exists():
        summary = summary_path.read_text(encoding="utf-8").strip()
        first = re.split(r"(?<=[.!?])\s+", summary, maxsplit=1)[0].strip()
        if first:
            if len(first) > 140:
                first = first[:137].rstrip() + "…"
            return [first]
    findings = load_json(cycle_dir / "assessment.json").get("findings") or []
    for finding in findings[:3]:
        if not isinstance(finding, dict):
            continue
        axis = finding.get("axis") or "finding"
        ev = str(finding.get("evidence") or "").strip()
        if len(ev) > 120:
            ev = ev[:117].rstrip() + "…"
        bullets.append(f"{axis}: {ev}" if ev else str(axis))
    return bullets or ["(see workbench assessment)"]


def finding_bullets(cycle_dir: Path, *, limit: int = 5) -> list[str]:
    return finding_bullets_from(cycle_dir / "assessment.json", limit=limit)


def finding_bullets_from(assessment_path: Path, *, limit: int = 5) -> list[str]:
    findings = load_json(assessment_path).get("findings") or []
    bullets: list[str] = []
    for finding in findings[:limit]:
        if not isinstance(finding, dict):
            continue
        sev = str(finding.get("severity") or "info")
        axis = str(finding.get("axis") or "finding")
        rule_id = str(finding.get("rule_id") or finding.get("ruleId") or "").strip()
        rule_prefix = f"`{rule_id}` · " if rule_id.startswith("DET.") or rule_id.startswith("AI.") else ""
        ev = _trim_line(str(finding.get("evidence") or ""), 100)
        summary = re.split(r"(?<=[.!?])\s+", ev, maxsplit=1)[0].strip() if ev else axis
        bullets.append(f"[{sev}] {rule_prefix}{axis} — {summary}")
    return bullets


def work_queue_lines(cycle_dir: Path) -> list[str]:
    items = _suggestion_items(cycle_dir)
    lines: list[str] = []
    for idx, item in enumerate(items, 1):
        title = str(item.get("title") or f"Suggestion {idx}").strip()
        axis = item.get("axis")
        suffix = f" ({axis})" if axis else ""
        lines.append(f"{idx}. {title}{suffix}")
    return lines


def _campaign_page_roster(campaign_dir: Path | None, *, page_total: int = 0) -> list[tuple[str, str]]:
    if campaign_dir is None or not campaign_dir.is_dir():
        return []
    roster: list[tuple[str, str]] = []
    summary_path = campaign_dir / "campaign-summary.json"
    if summary_path.is_file():
        summary = load_json(summary_path)
        queued = summary.get("pages_queued") or []
        if queued:
            title_by_slug: dict[str, str] = {}
            pages_root = campaign_dir / "pages"
            if pages_root.is_dir():
                for page_dir in pages_root.iterdir():
                    if not page_dir.is_dir():
                        continue
                    for iter_dir in sorted(page_dir.glob("iter-*")):
                        page_json = iter_dir / "page.json"
                        if page_json.is_file():
                            page = load_json(page_json)
                            title_by_slug[page_dir.name] = str(page.get("title") or page_dir.name)
                            break
            for slug in queued:
                roster.append((slug, title_by_slug.get(slug, slug)))
            if page_total > 0 and len(roster) > page_total:
                roster = roster[:page_total]
            return roster
    pages_root = campaign_dir / "pages"
    if pages_root.is_dir():
        for page_dir in sorted(p for p in pages_root.iterdir() if p.is_dir()):
            slug = page_dir.name
            title = slug
            for iter_dir in sorted(page_dir.glob("iter-*")):
                page_json = iter_dir / "page.json"
                if page_json.is_file():
                    page = load_json(page_json)
                    title = str(page.get("title") or slug)
                    break
            roster.append((slug, title))
    if not roster:
        snap = campaign_dir / "manifest-snapshot.yaml"
        if snap.is_file():
            current_slug = ""
            current_title = ""
            for line in snap.read_text(encoding="utf-8").splitlines():
                slug_match = re.search(r"slug:\s*['\"]?([^'\"#\s]+)['\"]?", line)
                title_match = re.search(r"title:\s*(.+?)\s*$", line)
                if slug_match:
                    if current_slug:
                        roster.append((current_slug, current_title or current_slug))
                    current_slug = slug_match.group(1)
                    current_title = ""
                elif title_match and current_slug:
                    current_title = title_match.group(1).strip("'\"")
            if current_slug:
                roster.append((current_slug, current_title or current_slug))
    if page_total > 0 and len(roster) > page_total:
        roster = roster[:page_total]
    return roster


def _count_campaign_queued_jobs(campaign_dir: Path | None) -> int:
    if campaign_dir is None or not campaign_dir.is_dir():
        return 0
    total = 0
    pages_root = campaign_dir / "pages"
    if not pages_root.is_dir():
        return 0
    for iter_dir in pages_root.glob("*/*/iter-*"):
        jobs_manifest = iter_dir / "implement-jobs.json"
        if jobs_manifest.is_file():
            try:
                data = json.loads(jobs_manifest.read_text(encoding="utf-8"))
                total += len(data.get("jobs") or [])
            except (OSError, json.JSONDecodeError):
                total += len(list(iter_dir.glob("implement-job-r*.json")))
        else:
            total += len(list(iter_dir.glob("implement-job-r*.json")))
    return total


def applied_cursor_count(cycle_dir: Path) -> tuple[int, int]:
    """Return (applied_or_planned, total) from prompts on disk."""
    prompts_dir = cycle_dir / "pdca-prompts"
    total = len(list(prompts_dir.glob("*.md"))) if prompts_dir.is_dir() else 0
    if total == 0:
        if (cycle_dir / "pdca-prompt.md").exists():
            return (1, 1)
        return (0, 0)
    # Cursor runs leave agent logs inconsistently; treat prompt count as planned.
    return (total, total)


def build_start_message(
    *,
    consumer_id: str,
    page_slug: str,
    page_title: str,
    page_path: str,
    purpose: str,
    campaign_id: str,
    cycle_dir: Path,
    page_index: int | None = None,
    page_total: int | None = None,
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    purpose_clean = clean_purpose(purpose, page_title=page_title)
    progress = ""
    if page_index and page_total:
        progress = f"\nProgress: page {page_index}/{page_total}"
    title = page_title or page_slug
    return (
        f"{message_head(consumer_id, 'START', workcell=workcell)} · `{page_slug}`\n"
        f"Campaign: `{campaign_id}`\n"
        f"Page: {title}\n"
        f"Route: `{page_path or '—'}`\n"
        f"Purpose: {purpose_clean}"
        f"{progress}\n"
        f"Ref: `{short_cycle_ref(cycle_dir)}`"
    )


def build_cycle_digest_message(
    *,
    consumer_id: str,
    page_slug: str,
    iteration: int,
    cycle_dir: Path,
    campaign_id: str = "",
    cursor_applied: int | None = None,
    cursor_total: int | None = None,
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    """Rich Matrix digest: scores, findings, implemented work, workbench path (new message, not status edit)."""
    scores = load_json(cycle_dir / "scores.json")
    gates = load_json(cycle_dir / "gates.json")
    verdict = verdict_label(gates, scores)
    before = scores.get("before") or {}
    after = scores.get("after") or {}
    lines = [
        f"{message_head(consumer_id, f'{verdict} DIGEST', workcell=workcell)} · `{page_slug}` · iter {iteration}",
        "",
        "**Score**",
        score_line(scores, gates),
    ]
    if before and after:
        axis_bits = []
        for key in ("page_identity", "human_friendliness", "enterprise_ux", "job_budget"):
            b = before.get(key)
            a = after.get(key)
            if b is not None and a is not None and b != a:
                axis_bits.append(f"{key.replace('_', ' ')} {b}→{a}")
        if axis_bits:
            lines.append(f"Axes: {', '.join(axis_bits)}")

    finding_lines = finding_bullets(cycle_dir, limit=4)
    if finding_lines:
        lines.extend(["", "**Findings addressed (assessment)**"])
        for bullet in finding_lines:
            lines.append(f"- {bullet}")

    items = _suggestion_items(cycle_dir)
    if items:
        lines.extend(["", "**Implemented**"])
        for item in items:
            rank = item.get("rank")
            title = str(item.get("title") or item.get("id") or "Suggestion").strip()
            prefix = f"{rank}. " if rank else "- "
            do_items = item.get("do") if isinstance(item.get("do"), list) else []
            lines.append(f"{prefix}{title}")
            for do_line in do_items[:2]:
                lines.append(f"  · {_trim_line(str(do_line), 120)}")
    elif (cycle_dir / "changes-summary.md").is_file():
        summary = (cycle_dir / "changes-summary.md").read_text(encoding="utf-8").strip()
        lines.extend(["", "**Summary**", _trim_line(summary, 400)])

    planned, planned_total = applied_cursor_count(cycle_dir)
    applied = cursor_applied if cursor_applied is not None else planned
    total = cursor_total if cursor_total is not None else planned_total
    if total:
        lines.extend(["", f"**Cursor:** {applied}/{total} suggestion(s) applied"])

    lines.extend(
        [
            "",
            "**Workbench**",
            f"`{cycle_dir}`",
        ]
    )
    if campaign_id:
        lines.append(f"Campaign: `{campaign_id}`")
    lines.append("")
    lines.append("_Before/after screenshot follows in the next message._")
    return "\n".join(lines)


def build_complete_message(
    *,
    consumer_id: str,
    page_slug: str,
    iteration: int,
    cycle_dir: Path,
    campaign_id: str = "",
    page_index: int | None = None,
    page_total: int | None = None,
    cursor_applied: int | None = None,
    cursor_total: int | None = None,
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    scores = load_json(cycle_dir / "scores.json")
    gates = load_json(cycle_dir / "gates.json")
    verdict = verdict_label(gates, scores)
    gate_line = format_gate_line(gates, scores)
    bullets = suggestion_bullets(cycle_dir)
    planned, planned_total = applied_cursor_count(cycle_dir)
    applied = cursor_applied if cursor_applied is not None else planned
    total = cursor_total if cursor_total is not None else planned_total

    lines = [
        f"{message_head(consumer_id, verdict, workcell=workcell)} · `{page_slug}` · iter {iteration}",
        f"Score: {score_line(scores, gates)}",
        f"Gates: {gate_line}",
    ]
    if total:
        lines.append(f"Cursor: applied/planned {applied}/{total}")
    if bullets:
        lines.append("Focus:")
        for bullet in bullets[:5]:
            lines.append(f"- {bullet}")
    progress = ""
    if page_index and page_total:
        progress = f"\nCampaign: `{campaign_id or '—'}` · page {page_index}/{page_total}"
    elif campaign_id:
        progress = f"\nCampaign: `{campaign_id}`"
    lines.append(f"Ref: `{short_cycle_ref(cycle_dir)}`{progress}")
    return "\n".join(lines)


def build_progress_message(
    *,
    consumer_id: str,
    page_slug: str,
    iteration: int,
    status: str,
    detail: str = "",
    campaign_id: str = "",
    eta_seconds: int | None = None,
    cursor_applied: int | None = None,
    cursor_total: int | None = None,
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    status_clean = (status or "working").strip()
    detail_clean = (detail or "").strip()
    lines = [
        f"{message_head(consumer_id, 'LIVE', workcell=workcell)} · `{page_slug}` · iter {iteration}",
        f"Status: {status_clean}",
    ]
    if detail_clean:
        lines.append(detail_clean)
    if cursor_total and cursor_total > 0:
        applied = cursor_applied if cursor_applied is not None else 0
        lines.append(f"Cursor: {applied}/{cursor_total} suggestion(s)")
    if eta_seconds is not None and eta_seconds > 0:
        minutes = max(1, round(eta_seconds / 60))
        if eta_seconds < 60:
            lines.append(f"After screenshot ETA: ~{eta_seconds}s")
        else:
            lines.append(f"After screenshot ETA: ~{minutes} min")
    if campaign_id:
        lines.append(f"Campaign: `{campaign_id}`")
    return "\n".join(lines)


def build_live_status_message(
    *,
    consumer_id: str,
    page_slug: str,
    iteration: int,
    phase: str,
    cycle_dir: Path,
    campaign_id: str = "",
    page_index: int | None = None,
    page_total: int | None = None,
    page_title: str = "",
    page_path: str = "",
    purpose: str = "",
    status: str = "",
    detail: str = "",
    eta_seconds: int | None = None,
    cursor_applied: int | None = None,
    cursor_total: int | None = None,
) -> str:
    """Single message body for cycle-start / progress / complete (edited in place)."""
    if phase == "cycle-start":
        return build_start_message(
            consumer_id=consumer_id,
            page_slug=page_slug,
            page_title=page_title,
            page_path=page_path,
            purpose=purpose,
            campaign_id=campaign_id,
            cycle_dir=cycle_dir,
            page_index=page_index,
            page_total=page_total,
        )
    if phase == "cycle-complete":
        return build_complete_message(
            consumer_id=consumer_id,
            page_slug=page_slug,
            iteration=iteration,
            cycle_dir=cycle_dir,
            campaign_id=campaign_id,
            page_index=page_index,
            page_total=page_total,
            cursor_applied=cursor_applied,
            cursor_total=cursor_total,
        )
    return build_progress_message(
        consumer_id=consumer_id,
        page_slug=page_slug,
        iteration=iteration,
        status=status,
        detail=detail,
        campaign_id=campaign_id,
        eta_seconds=eta_seconds,
        cursor_applied=cursor_applied,
        cursor_total=cursor_total,
    )


def matrix_replace_content(body: str, event_id: str, *, msgtype: str = "m.text") -> dict[str, Any]:
    """Build m.replace payload for live status edits."""
    content = matrix_message_content(body, msgtype=msgtype)
    return {
        **content,
        "m.new_content": dict(content),
        "m.relates_to": {
            "rel_type": "m.replace",
            "event_id": event_id,
        },
    }


def build_campaign_message(
    *,
    consumer_id: str,
    campaign_id: str,
    event: str,
    page_total: int = 0,
    pages_done: int = 0,
    status: str = "",
    campaign_dir: Path | None = None,
    pages_analyzed: int | None = None,
    pages_implemented: int | None = None,
    workcell: str | None = WORKCELL_ORCHESTRATOR,
) -> str:
    if event == "campaign-start":
        head = "CAMPAIGN START"
    elif event == "campaign-analysis-complete":
        head = "CAMPAIGN ANALYSIS DONE"
    elif event == "campaign-complete":
        head = "CAMPAIGN DONE"
    else:
        head = event.upper()
    lines = [
        message_head(consumer_id, head, workcell=workcell),
        f"Campaign: `{campaign_id}`",
    ]
    roster = _campaign_page_roster(campaign_dir, page_total=page_total)
    queued_jobs = _count_campaign_queued_jobs(campaign_dir)
    if event == "campaign-start" and roster:
        lines.append("Pages in this run:")
        for slug, title in roster[:16]:
            label = title if title != slug else slug
            lines.append(f"- `{slug}` — {label}")
        if len(roster) > 16:
            lines.append(f"- …and {len(roster) - 16} more")
    if page_total:
        if event == "campaign-start" and queued_jobs:
            lines.append(f"Implement jobs queued so far: **{queued_jobs}**")
        elif event == "campaign-start" and page_total:
            lines.append(f"Expect up to **~{page_total * 2}** implement jobs (typical 1–2 suggestions per page)")
        if event == "campaign-analysis-complete" or (
            event == "campaign-complete" and status and "analysis complete" in status
        ):
            analyzed = pages_analyzed if pages_analyzed is not None else pages_done
            lines.append(f"Pages analyzed: {analyzed}/{page_total}")
            if queued_jobs:
                lines.append(f"Suggestions queued for implement: **{queued_jobs}**")
        elif event == "campaign-complete" and status and "full cycle" in status:
            analyzed = pages_analyzed if pages_analyzed is not None else page_total
            lines.append(f"Pages analyzed: {analyzed}/{page_total}")
            if pages_implemented is not None:
                lines.append(f"Pages implemented: {pages_implemented}")
            lines.append(f"Gates passed: {pages_done}/{page_total}")
        elif event == "campaign-complete":
            lines.append(f"Pages: {pages_done}/{page_total} done")
        else:
            lines.append(f"Pages queued: {page_total}")
    if status:
        lines.append(f"Status: {status}")
    if campaign_dir is not None:
        lines.append(f"Ref: `{campaign_dir.name}`")
    return "\n".join(lines)


def matrix_message_content(body: str, *, msgtype: str = "m.text") -> dict[str, Any]:
    """Build Element-friendly rich text without requiring the markdown package."""
    text = (body or "").strip()
    if not text:
        return {"msgtype": msgtype, "body": ""}
    return {
        "msgtype": msgtype,
        "body": text,
        "format": "org.matrix.custom.html",
        "formatted_body": _markdownish_to_html(text),
    }


def _markdownish_to_html(text: str) -> str:
    lines = text.split("\n")
    out: list[str] = []
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for line in lines:
        bullet = re.match(r"^[-*]\s+(.+)$", line)
        if bullet:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_inline_md(bullet.group(1))}</li>")
            continue
        close_list()
        if not line.strip():
            out.append("<br/>")
            continue
        out.append(f"<p>{_inline_md(line)}</p>")
    close_list()
    return "".join(out)


def _inline_md(text: str) -> str:
    escaped = html.escape(text)

    def code_repl(match: re.Match[str]) -> str:
        return f"<code>{match.group(1)}</code>"

    def bold_repl(match: re.Match[str]) -> str:
        return f"<strong>{match.group(1)}</strong>"

    escaped = re.sub(r"`([^`]+)`", code_repl, escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", bold_repl, escaped)
    return escaped


def image_label(
    kind: str,
    page_slug: str,
    *,
    width: int | None = None,
    height: int | None = None,
) -> str:
    label = "Before" if kind == "before" else "After" if kind == "after" else kind.title()
    base = f"{label} — {page_slug}"
    if width and height:
        return f"{base} ({width}×{height}px full scroll)"
    return base


def build_pickup_choice_message(
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    prior_campaign_id: str,
    suggestion_count: int,
    suggestion_titles: list[str] | None = None,
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    """Ask operator to reuse prior findings or start a fresh assessment."""
    titles = suggestion_titles or []
    lines = [
        f"{message_head(consumer_id, 'PICKUP?', workcell=workcell)} · `{page_slug}`",
        f"Campaign: `{campaign_id}`",
        (
            f"Prior run `{prior_campaign_id}` has **{suggestion_count}** "
            "unimplemented suggestion(s):"
        ),
    ]
    for title in titles[:5]:
        lines.append(f"- {title}")
    if len(titles) > 5:
        lines.append(f"- …and {len(titles) - 5} more")
    lines.extend(
        [
            "Reply in this thread:",
            "- **pickup** — reuse prior findings (skip new ChatGPT for this page)",
            "- **fresh** / **overt** — new assessment from scratch",
        ]
    )
    return "\n".join(lines)


def build_suggestion_approval_message(
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    suggestions: list[dict[str, Any]],
    scores: dict[str, Any] | None = None,
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    """Ask operator to approve/reorder GPT suggestions before Cursor runs."""
    scores = scores or {}
    overall = scores.get("overall", "?")
    lines = [
        f"{message_head(consumer_id, 'APPROVE?', workcell=workcell)} · `{page_slug}`",
        f"Campaign: `{campaign_id}` · assessment overall **{_fmt_score(overall)}**",
        f"Ranked suggestions (**{len(suggestions)}**) — layout → controls → polish; reply before Cursor:",
    ]
    for idx, item in enumerate(suggestions[:5], 1):
        title = str(item.get("title") or f"Suggestion {idx}")
        sev = str(item.get("severity") or "warn")
        axis = str(item.get("axis") or "?")
        rule = str(item.get("rule_id") or "null")
        ks = str(item.get("suggested_ks_component") or "null")
        evidence = str(item.get("evidence") or item.get("uplift_rationale") or "")
        if len(evidence) > 100:
            evidence = evidence[:97].rstrip() + "…"
        phase = classify_ux_lane(item)
        lines.append(f"**{idx}.** [{phase}] {title}")
        lines.append(f"   {sev} · {axis} · `{rule}` · KS `{ks}`")
        if evidence:
            lines.append(f"   _{evidence}_")
        alts = item.get("alternatives") or []
        for alt in alts[:2]:
            if not isinstance(alt, dict):
                continue
            label = str(alt.get("label") or "Alt")
            scope = str(alt.get("scope") or "")
            lines.append(f"   - {label} ({scope})")
    if len(suggestions) > 5:
        lines.append(f"- …and {len(suggestions) - 5} more (approve by rank number)")
    lines.extend(
        [
            "Reply in this thread:",
            "- **approve all** — run Cursor for every suggestion",
            "- **approve 1,3** — run only selected ranks",
            "- **reorder 3,1,2 then approve all** — change priority order",
            "- **skip** / **reject** / **none** — no Cursor runs this cycle",
            "- **fresh** — discard assessment and re-run ChatGPT",
        ]
    )
    return "\n".join(lines)


def repo_relative_path(path: str | Path, *, base: str | Path) -> str:
    """Return path relative to base when possible."""
    try:
        return Path(path).resolve().relative_to(Path(base).resolve()).as_posix()
    except ValueError:
        return str(path)


def build_assessment_brief_message(
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    cycle_dir: Path,
    page_title: str = "",
    page_path: str = "",
    purpose: str = "",
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    assessment = load_json(cycle_dir / "assessment.json")
    page = load_json(cycle_dir / "page.json")
    title = page_title or str(page.get("title") or page_slug)
    route = page_path or str(page.get("path") or "—")
    purpose_clean = clean_purpose(purpose or str(page.get("purpose") or ""), page_title=title)

    func = assessment.get("functionality_summary") or {}
    intended_job = str(func.get("intended_job") or "").strip()

    platinum_path = cycle_dir / "platinum-overall.json"
    platinum = load_json(platinum_path) if platinum_path.is_file() else {}
    scores = load_json(cycle_dir / "scores.json") if (cycle_dir / "scores.json").is_file() else {}
    before = scores.get("before") or {}
    band_label = ""
    if platinum.get("scoreBand"):
        band_label = str(platinum["scoreBand"].get("label") or "")
    elif before.get("scoreBand"):
        band_label = str(before["scoreBand"].get("label") or "")
    platinum_overall = platinum.get("overall") or before.get("overall")
    top_damage = platinum.get("topDamageContributors") or []

    findings = finding_bullets(cycle_dir)
    queue = work_queue_lines(cycle_dir)
    job_count = len(queue)

    lines = [
        f"{message_head(consumer_id, 'ASSESSMENT BRIEF', workcell=workcell)} · `{page_slug}`",
        f"Page: {title} · Route: `{route}`",
    ]
    if purpose_clean:
        lines.append(f"Purpose: {purpose_clean}")
    if intended_job:
        lines.append(f"User job: {intended_job}")
    if band_label:
        if platinum_overall is not None and element_operator_mode_enabled():
            lines.append(f"Platinum band: **{band_label}** ({_fmt_score(platinum_overall)})")
        else:
            lines.append(f"Platinum band: **{band_label}**")
    if top_damage:
        lines.append("Top score drivers:")
        for item in top_damage[:3]:
            msg = str(item.get("message") or item.get("ruleId") or "").strip()
            if msg:
                lines.append(f"- {msg}")
    if findings:
        lines.append("Findings:")
        for bullet in findings:
            lines.append(f"- {bullet}")
    if queue:
        noun = "changes" if job_count != 1 else "change"
        lines.append(f"Work queued (**{job_count}** {noun} for implement phase):")
        lines.extend(queue)
    lines.append("Before screenshot: baseline for the above — edits follow in implement phase.")
    lines.append(f"Ref: `{short_cycle_ref(cycle_dir)}`")
    if campaign_id:
        lines.append(f"Campaign: `{campaign_id}`")
    return "\n".join(lines)


def build_det_scan_report_message(
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    cycle_dir: Path,
    page_title: str = "",
    page_path: str = "",
    purpose: str = "",
    workcell: str | None = WORKCELL_UX_ANALYZER,
) -> str:
    """Operator report after local DET scan (no GPT)."""
    det_path = cycle_dir / "det-assessment.json"
    assessment = load_json(det_path) if det_path.is_file() else load_json(cycle_dir / "assessment.json")
    page = load_json(cycle_dir / "page.json")
    scores = load_json(cycle_dir / "scores.json") if (cycle_dir / "scores.json").is_file() else {}
    before = scores.get("before") or assessment.get("scores") or {}
    title = page_title or str(page.get("title") or page_slug)
    route = page_path or str(page.get("path") or "—")
    purpose_clean = clean_purpose(purpose or str(page.get("purpose") or ""), page_title=title)

    findings = finding_bullets_from(det_path if det_path.is_file() else cycle_dir / "assessment.json", limit=8)
    queue: list[str] = []
    for item in assessment.get("prioritized_suggestions") or []:
        if not isinstance(item, dict):
            continue
        rank = item.get("rank") or len(queue) + 1
        rule_id = str(item.get("rule_id") or "").strip()
        rule_bit = f" · `{rule_id}`" if rule_id else ""
        queue.append(f"{rank}. {item.get('title') or 'DET remediation'}{rule_bit}")

    det_ok = scores.get("deterministic_ok")
    overall = before.get("overall")
    finding_count = len(assessment.get("findings") or [])

    lines = [
        f"{message_head(consumer_id, 'DET SCAN REPORT', workcell=workcell)} · `{page_slug}`",
        f"Page: {title} · Route: `{route}`",
    ]
    if purpose_clean:
        lines.append(f"Purpose: {purpose_clean}")
    if overall is not None:
        lines.append(f"Deterministic score: **{_fmt_score(overall)}** · failing rules: **{finding_count}**")
    raw_findings = assessment.get("findings") or []
    if finding_count > 0 or findings:
        severities: dict[str, int] = {}
        for item in raw_findings:
            if isinstance(item, dict):
                sev = str(item.get("severity") or "unknown").lower()
                severities[sev] = severities.get(sev, 0) + 1
        sev_bits = ", ".join(f"{key}: {value}" for key, value in sorted(severities.items()))
        count = finding_count or len(findings)
        suffix = f" ({sev_bits})" if sev_bits else ""
        lines.append(f"Scanner: **open DET findings: {count}**{suffix}")
    elif det_ok is False:
        lines.append("Scanner: **FAIL** — blocker/critical DET; remediate before AI residual assess.")
    else:
        lines.append("Scanner: **PASS** — no open DET violations.")
    if findings:
        lines.append("DET findings:")
        for bullet in findings:
            lines.append(f"- {bullet}")
    elif finding_count == 0:
        lines.append("DET findings: none — proceed to AI residual analysis.")
    if queue:
        noun = "remediations" if len(queue) != 1 else "remediation"
        lines.append(f"DET work queue (**{len(queue)}** {noun} for implement phase):")
        lines.extend(queue)
    else:
        lines.append("DET work queue: empty — skip deterministic remediate; AI phase next.")
    lines.append(f"Ref: `{short_cycle_ref(cycle_dir)}`")
    if campaign_id:
        lines.append(f"Campaign: `{campaign_id}`")
    return "\n".join(lines)


def build_ai_residual_brief_message(
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    cycle_dir: Path,
    page_title: str = "",
    page_path: str = "",
    purpose: str = "",
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    """Operator report after ChatGPT AI-only assess (residual AI.* rules)."""
    ai_path = cycle_dir / "ai-assessment.json"
    assessment = load_json(ai_path) if ai_path.is_file() else load_json(cycle_dir / "assessment.json")
    page = load_json(cycle_dir / "page.json")
    title = page_title or str(page.get("title") or page_slug)
    route = page_path or str(page.get("path") or "—")
    purpose_clean = clean_purpose(purpose or str(page.get("purpose") or ""), page_title=title)

    func = assessment.get("functionality_summary") or {}
    intended_job = str(func.get("intended_job") or "").strip()
    findings = finding_bullets_from(ai_path if ai_path.is_file() else cycle_dir / "assessment.json", limit=6)

    queue: list[str] = []
    for item in assessment.get("prioritized_suggestions") or []:
        if not isinstance(item, dict):
            continue
        rank = item.get("rank") or len(queue) + 1
        rule_id = str(item.get("rule_id") or "").strip()
        rule_bit = f" · `{rule_id}`" if rule_id else ""
        queue.append(f"{rank}. {item.get('title') or 'AI suggestion'}{rule_bit}")

    lines = [
        f"{message_head(consumer_id, 'AI RESIDUAL BRIEF', workcell=workcell)} · `{page_slug}`",
        f"Page: {title} · Route: `{route}`",
    ]
    if purpose_clean:
        lines.append(f"Purpose: {purpose_clean}")
    if intended_job:
        lines.append(f"User job: {intended_job}")
    lines.append("Source: ChatGPT · **AI.*** rules only (DET already scanned locally).")
    if findings:
        lines.append("AI findings:")
        for bullet in findings:
            lines.append(f"- {bullet}")
    if queue:
        noun = "suggestions" if len(queue) != 1 else "suggestion"
        lines.append(f"AI work queue (**{len(queue)}** {noun} for implement phase):")
        lines.extend(queue)
    else:
        lines.append("AI work queue: empty — no residual AI remediate this cycle.")
    summary = str(assessment.get("changes_summary") or "").strip()
    if summary:
        lines.append(f"Summary: {_trim_line(summary, 220)}")
    lines.append(f"Ref: `{short_cycle_ref(cycle_dir)}`")
    if campaign_id:
        lines.append(f"Campaign: `{campaign_id}`")
    return "\n".join(lines)


def build_analysis_done_message(
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    job_count: int,
    cycle_ref: str = "",
    operator_mode: bool = False,
    workcell: str | None = WORKCELL_UX_IMPROVER,
) -> str:
    if operator_mode:
        noun = "changes" if job_count != 1 else "change"
        return (
            f"{message_head(consumer_id, 'ANALYSIS DONE', workcell=workcell)} · `{page_slug}` · "
            f"**{job_count}** {noun} queued — implement phase next"
        )
    lines = [
        f"{message_head(consumer_id, 'ANALYSIS DONE', workcell=workcell)} · `{page_slug}`",
        f"Campaign: `{campaign_id}` · **{job_count}** suggestion(s) queued",
    ]
    if cycle_ref:
        lines.append(f"Ref: `{cycle_ref}`")
    return "\n".join(lines)


def build_implement_question_message(
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    job: dict[str, Any],
    plan_excerpt: str,
    cycle_ref: str = "",
    mention_operator: bool = False,
    split_mode: bool = False,
    dispatch_implement: bool = False,
    compact: bool = False,
    scope_title: str = "",
    operator_mode: bool = False,
    workcell: str | None = WORKCELL_IMPLEMENTATION,
) -> str:
    """Post IMPLEMENT? job card for implementation_worker."""
    rank = job.get("rank", "?")
    total = job.get("total", "?")
    model = job.get("model", "composer-2.5")
    job_id = job.get("job_id", "")
    lines = [
        f"{message_head(consumer_id, 'IMPLEMENT?', workcell=workcell)} · `{page_slug}` · suggestion **{rank}/{total}**",
    ]
    if operator_mode:
        if scope_title:
            lines.append(f"Scope: {scope_title}")
    else:
        lines.extend(
            [
                f"Campaign: `{campaign_id}` · model `{model}`",
                f"job_id: `{job_id}`",
            ]
        )
        if cycle_ref:
            lines.append(f"Ref: `{cycle_ref}`")
        plan_path = job.get("plan_path") or ""
        plan_source = job.get("plan_source") or ""
        repo_root = job.get("repo_root") or ""
        if plan_path and repo_root:
            lines.append(f"Plan: `{repo_relative_path(plan_path, base=repo_root)}`")
        elif plan_path:
            lines.append(f"Plan: `{plan_path}`")
    if mention_operator:
        lines.append(f"{FORGEADMIN_MENTION} — reply **implement** · **hold** · **retry** · **abort**")
    elif dispatch_implement:
        lines.append("Auto-dispatch — no reply required unless you want **hold**.")
    elif split_mode:
        lines.append("Queued for implementation phase — no reply required unless you want **hold**.")
    else:
        lines.append("Auto-dispatch — no reply required unless you want **hold**.")
    if scope_title and not operator_mode:
        lines.append(f"Scope: {scope_title}")
    if not operator_mode:
        if compact:
            plan_source = job.get("plan_source") or ""
            if plan_source:
                lines.append(f"Plan on disk: `{plan_source}`")
        else:
            lines.append("")
            if plan_excerpt:
                lines.append(plan_excerpt)
    from implement_job import job_json_fence

    if element_include_job_json() and not operator_mode:
        lines.append("")
        lines.append(job_json_fence(job))
    return "\n".join(lines)


def build_implement_start_message(
    *,
    consumer_id: str,
    page_slug: str,
    job_id: str,
    rank: int,
    total: int,
    model: str = "composer-2.5",
    operator_mode: bool = False,
    scope_title: str = "",
    workcell: str | None = WORKCELL_IMPLEMENTATION,
) -> str:
    lines = [f"{message_head(consumer_id, 'IMPLEMENT START', workcell=workcell)} · `{page_slug}` · **{rank}/{total}**"]
    if operator_mode:
        if scope_title:
            lines.append(f"Scope: {scope_title}")
    else:
        lines.append(f"job_id: `{job_id}` · model `{model}`")
    lines.append("Running Cursor implementation…")
    return "\n".join(lines)


def build_implement_done_message(
    *,
    consumer_id: str,
    page_slug: str,
    job_id: str,
    passed: bool,
    scores: dict[str, Any] | None = None,
    gates: dict[str, Any] | None = None,
    summary: str = "",
    mention_operator: bool = False,
    operator_mode: bool = False,
    scope_title: str = "",
    rank: int | None = None,
    total: int | None = None,
    workcell: str | None = WORKCELL_IMPLEMENTATION,
    artifact_paths: list[tuple[str, Path | str]] | None = None,
    improvement_essence: str = "",
) -> str:
    scores = scores or {}
    gates_payload = gates or {}
    verdict = "PASS" if passed else "FAIL"
    score_text = score_line(scores, {"gates": gates_payload})
    rank_suffix = ""
    if rank is not None and total is not None:
        rank_suffix = f" · **{rank}/{total}**"
    lines = [f"{message_head(consumer_id, 'IMPLEMENT DONE', workcell=workcell)} · `{page_slug}` · **{verdict}**{rank_suffix}"]
    if improvement_essence:
        lines.append(improvement_essence.strip())
    elif operator_mode and scope_title:
        lines.append(f"Scope: {scope_title}")
    if operator_mode:
        lines.append(f"Score: {score_text}")
    else:
        lines.append(f"job_id: `{job_id}` · {score_text}")
    gate_line = format_gate_line({"gates": gates_payload}, scores)
    if gate_line and gate_line != "gates pending":
        lines.append(f"Gates: {gate_line}")
    if summary:
        lines.append(summary)
    if artifact_paths:
        lines.append("Artifacts:")
        for label, raw in artifact_paths:
            path = Path(raw).expanduser().resolve()
            lines.append(f"- {label}: `{path}`")
    if mention_operator or not passed:
        lines.append(
            f"{FORGEADMIN_MENTION} — reply **retry** · **hold** · **abort** if you want a different next step."
        )
    return "\n".join(lines)


def build_implement_done_image_caption(
    done_body: str,
    *,
    page_slug: str,
    implement_rank: int | None = None,
    implement_total: int | None = None,
) -> str:
    """Caption for the before/after Matrix image — one message with text + image."""
    from matrix_compare_image import compare_highlights_enabled, compare_image_label

    legend = compare_image_label(
        page_slug,
        has_after=True,
        implement_rank=implement_rank,
        implement_total=implement_total,
        highlighted=compare_highlights_enabled(),
    )
    header_line = legend.split("\n\n")[0]
    return f"{done_body.strip()}\n\n{header_line}"
