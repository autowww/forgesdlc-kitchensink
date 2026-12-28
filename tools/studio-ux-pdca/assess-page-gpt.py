#!/usr/bin/env python3
"""ChatGPT UX assessment for Studio UX PDCA (CDP-attached Edge)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parent / "prompts"
PROMPT_FILE = PROMPT_DIR / "assess-studio-ux.txt"
AI_RESIDUAL_PROMPT_FILE = PROMPT_DIR / "assess-studio-ux-ai-residual.txt"
INCLUDES_DIR = PROMPT_DIR / "includes"
LIB_DIR = Path(__file__).resolve().parent / "lib"
DESCRIPTION_MAX_CHARS = int(os.environ.get("STUDIO_UX_DESCRIPTION_MAX_CHARS", "8000"))
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))
from load_ruleset import format_prompt_appendix, validate_findings, rules_for_ux_lane  # noqa: E402
from emit_pdca_prompts import emit_pdca_prompts, MAX_SUGGESTIONS  # noqa: E402
from validate_suggestions import validate_suggestions  # noqa: E402
from lane_assessment import (  # noqa: E402
    filter_assessment_for_lane,
    lane_budget,
    lane_open_suggestion_cap,
    should_skip_lane,
)
from suggestion_phases import VALID_UX_LANES, classify_ux_lane  # noqa: E402


def _load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _is_issuer_hub_route(page: dict) -> bool:
    path = str(page.get("path") or "")
    url = str(page.get("url") or "")
    return "/companies/" in path or "/companies/" in url


def _mock_assessment(cycle_dir: Path) -> dict:
    desc = _load_text(cycle_dir / "description.md")
    page = {}
    page_json = cycle_dir / "page.json"
    if page_json.exists():
        page = json.loads(page_json.read_text(encoding="utf-8"))
    h1 = (page.get("h1") or "").lower()
    rail = (page.get("active_rail_label") or "").lower()
    title_mismatch = h1 != rail and h1 and rail and not _is_issuer_hub_route(page)
    h2 = int(page.get("h2_count") or 0)
    base = 45 if title_mismatch or h2 > 4 else 58
    return {
        "scores": {
            "page_identity": 30 if title_mismatch else 70,
            "job_budget": 35 if h2 > 4 else 65,
            "control_density": 40,
            "human_outcome": base,
            "wiki_functionality": 100,
            "enterprise_ux": base,
            "human_friendliness": base,
            "overall": base,
        },
        "findings": [
            {
                "severity": "critical" if title_mismatch else "major",
                "axis": "page_identity" if title_mismatch else "job_budget",
                "rule_id": "DET.STUDIO.TITLE_NAV_MATCH" if title_mismatch else "DET.STUDIO.JOB_BUDGET",
                "evidence": desc[:400] or "DOM density / title mismatch",
                "suggested_ks_component": "Svc",
            }
        ],
        "wiki_gaps": [],
        "prioritized_suggestions": [
            {
                "rank": 1,
                "id": "title-nav-match" if title_mismatch else "watchlists-tab-jobs",
                "title": (
                    "Align H1 with active rail label"
                    if title_mismatch
                    else "Move Screen and Alerts behind Svc tabs"
                ),
                "axis": "page_identity" if title_mismatch else "job_budget",
                "rule_id": "DET.STUDIO.TITLE_NAV_MATCH" if title_mismatch else "DET.STUDIO.JOB_BUDGET",
                "severity": "critical" if title_mismatch else "major",
                "expected_uplift": "high",
                "uplift_rationale": (
                    "Restores page identity and navigation trust"
                    if title_mismatch
                    else "Removes competing jobs from first viewport"
                ),
                "suggested_ks_component": "Svc",
                "evidence": desc[:280] or "DOM density / title mismatch",
                "plan": [
                    (
                        "Goal: H1 matches active rail label"
                        if title_mismatch
                        else "Goal: one primary list-review job in first viewport"
                    ),
                    f"Rule: {'DET.STUDIO.TITLE_NAV_MATCH' if title_mismatch else 'DET.STUDIO.JOB_BUDGET'}",
                    "KS component: Svc",
                ],
                "do": (
                    [
                        "Rename H1 to match the active app-rail label",
                        "Verify rail subtitle does not override page identity",
                    ]
                    if title_mismatch
                    else [
                        "Remount watchlists center pane with Svc tabs",
                        "Demote Screen and Alerts behind tab panels",
                        "Keep one primary CTA per tab",
                    ]
                ),
                "check": [
                    "pytest -q",
                    "cd studio-ui && npx playwright test tests/api-smoke.spec.ts",
                ],
                "adjust": [
                    "Re-capture full scroll if density findings remain after IA remount"
                ],
            }
        ],
        "changes_summary": "Align H1 with rail; tab secondary jobs; reduce control density.",
        "_source": "mock",
        "_mock": True,
    }


def _truncate_text(text: str, *, max_chars: int = DESCRIPTION_MAX_CHARS) -> str:
    if len(text) <= max_chars:
        return text
    return (
        text[: max_chars - 120].rstrip()
        + f"\n\n…(truncated — {len(text) - max_chars} chars omitted for token budget)\n"
    )


def _load_page_include(page_type: str) -> str:
    include_path = INCLUDES_DIR / f"{page_type}.txt"
    if include_path.exists():
        return include_path.read_text(encoding="utf-8")
    return ""


def _det_context_block(cycle_dir: Path) -> str:
    parts: list[str] = []
    for name in ("det-assessment.json", "scores.json"):
        path = cycle_dir / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if name == "scores.json":
            findings = data.get("deterministic_findings") or []
            parts.append(
                "## Local DET scanner (already run — do not re-suggest these)\n\n"
                f"deterministic_ok: {data.get('deterministic_ok')}\n\n"
                f"```json\n{json.dumps(findings, indent=2)[:12000]}\n```"
            )
        else:
            parts.append(
                "## DET remediation batch (already planned or applied)\n\n"
                f"```json\n{json.dumps(data.get('prioritized_suggestions') or [], indent=2)[:8000]}\n```"
            )
        break
    return "\n\n".join(parts) if parts else "(no DET context on disk)"


def _filter_ai_lane(assessment: dict) -> dict:
    """Keep AI-lane findings and suggestions only."""
    out = dict(assessment)
    findings = []
    for f in out.get("findings") or []:
        if not isinstance(f, dict):
            continue
        rid = str(f.get("rule_id") or f.get("ruleId") or "")
        if rid.startswith("AI."):
            findings.append(f)
    out["findings"] = findings
    suggestions = []
    for s in out.get("prioritized_suggestions") or []:
        if not isinstance(s, dict):
            continue
        rid = str(s.get("rule_id") or "")
        if rid.startswith("AI."):
            suggestions.append(s)
    out["prioritized_suggestions"] = suggestions
    return out


def _build_prompt(cycle_dir: Path, *, ai_only: bool = False, ux_lane: str | None = None) -> str:
    description = _truncate_text(_load_text(cycle_dir / "description.md"))
    wiki = _load_text(cycle_dir / "wiki-context.md")
    prior = ""
    scores_path = cycle_dir / "scores.json"
    if scores_path.exists():
        prior = scores_path.read_text(encoding="utf-8")
    page_meta = {}
    page_json = cycle_dir / "page.json"
    if page_json.exists():
        page_meta = json.loads(page_json.read_text(encoding="utf-8"))
    is_wiki_page = bool(page_meta.get("requires_dual_wiki_gate")) or any(
        k in (page_meta.get("title") or "").lower() for k in ("wiki", "graph")
    )
    page_type = "wiki_graph" if is_wiki_page else "studio_ops"
    ks_base = os.environ.get("KS_PUBLIC_BASE", "https://ks.forgesdlc.com").rstrip("/")
    prompt_path = AI_RESIDUAL_PROMPT_FILE if ai_only else PROMPT_FILE
    template = prompt_path.read_text(encoding="utf-8")
    page_include = "" if ai_only else _load_page_include(page_type)
    sequence_include = "" if ai_only else _load_text(INCLUDES_DIR / "assessment-sequence.txt")
    screenshot = cycle_dir / "before.png"
    shot_note = (
        "A full-length screenshot of the scrollable main pane is ATTACHED to this message. "
        "Use it for **Phase 2 (layout / IA)** after reading wiki context. "
        "Judge the entire scroll, including below-the-fold sections."
        if screenshot.exists()
        else "(screenshot missing — Phase 2 must rely on DOM description only)"
    )
    det_block = _det_context_block(cycle_dir) if ai_only else ""
    appendix = format_prompt_appendix(ks_base, ux_lane=ux_lane)
    lane_include = ""
    if ux_lane and not ai_only:
        lane_path = INCLUDES_DIR / f"lane-{ux_lane}.txt"
        if lane_path.exists():
            lane_include = lane_path.read_text(encoding="utf-8")
    scenario_block = ""
    scenario_path = cycle_dir / "scenario-sequence.json"
    if scenario_path.exists() and ux_lane == "flow":
        scenario_block = (
            "## Scenario sequence (flow lane)\n\n"
            f"```json\n{scenario_path.read_text(encoding='utf-8')[:12000]}\n```\n\n"
        )
    if ai_only:
        appendix_lines = [
            line
            for line in appendix.splitlines()
            if "AI." in line or "KS remediation" in line or "Rule ID" in line or line.startswith("| `AI.")
            or line.startswith("|---")
            or line.startswith("## Enterprise")
        ]
        appendix = "\n".join(appendix_lines)
    body = (
        f"{template}\n\n---\n\n{appendix}\n\n"
    )
    if ai_only:
        body += f"## DET context (read-only)\n\n{det_block}\n\n"
    else:
        body += (
            f"## Assessment sequence\n\n{sequence_include}\n\n"
            f"{lane_include}\n\n"
            f"{scenario_block}"
            f"## Page type\n\n`{page_type}` — slug={page_meta.get('slug', '?')}, "
            f"title={page_meta.get('title', '?')}, path={page_meta.get('path', '?')}\n\n"
            f"{page_include}\n\n"
        )
    return (
        f"{body}"
        f"## Wiki context (Phase 1 — read first)\n\n{wiki or '(none — infer job from route title only)'}\n\n"
        f"## Screenshot (Phase 2 — layout / IA)\n\n{shot_note}\n\n"
        f"## Page description / DOM (confirm structure)\n\n{description}\n\n"
        f"## Prior scores\n\n{prior or '(none)'}\n"
    )


def _strip_fences(text: str) -> str:
    text = text.strip()
    fence = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", text)
    if fence:
        return fence.group(1).strip()
    return text


def _parse_assessment_json(text: str) -> dict:
    from forge_lcdl.kb.category_fragment import parse_json_from_text

    cleaned = _strip_fences(text).replace("\u201c", "'").replace("\u201d", "'")
    attempts = [cleaned]
    try:
        from json_repair import repair_json

        attempts.append(repair_json(cleaned))
    except ImportError:
        pass

    last_exc: Exception | None = None
    for candidate in attempts:
        try:
            return parse_json_from_text(candidate)
        except (ValueError, json.JSONDecodeError) as exc:
            last_exc = exc
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

    match = re.search(r"\{[\s\S]*\}", cleaned)
    if match:
        blob = match.group(0)
        try:
            from json_repair import repair_json

            return json.loads(repair_json(blob))
        except Exception:
            try:
                return json.loads(blob)
            except json.JSONDecodeError:
                pass
    raise ValueError(f"ChatGPT response is not valid assessment JSON: {last_exc}") from last_exc


def _prepare_attach_file(screenshot: Path) -> Path:
    """Prefer JPEG under ~3.5MB for ChatGPT upload."""
    if not screenshot.exists():
        return screenshot
    size = screenshot.stat().st_size
    if size < 3_500_000:
        return screenshot
    try:
        from PIL import Image

        jpg = screenshot.with_suffix(".jpg")
        im = Image.open(screenshot).convert("RGB")
        im.save(jpg, "JPEG", quality=78, optimize=True)
        return jpg
    except Exception:
        return screenshot


def _attach_screenshot(page, screenshot: Path) -> bool:
    """Attach screenshot to ChatGPT composer."""
    if not screenshot.exists():
        return False
    attach_path = _prepare_attach_file(screenshot)

    def _try_set_files(sel: str) -> bool:
        loc = page.locator(sel)
        if loc.count() == 0:
            return False
        try:
            loc.first.set_input_files(str(attach_path))
            page.wait_for_timeout(2500)
            return True
        except Exception:
            return False

    # Prefer known ChatGPT upload inputs (PNG → photos or files).
    for sel in ("#upload-photos", "#upload-files", "input[type='file']"):
        if _try_set_files(sel):
            return True

    # Reveal composer plus menu, then retry.
    try:
        plus = page.locator("[data-testid='composer-plus-btn'], button[aria-label*='Add files' i]").first
        if plus.count() > 0:
            plus.click(timeout=5000)
            page.wait_for_timeout(800)
            for sel in ("#upload-photos", "#upload-files", "input[type='file']"):
                if _try_set_files(sel):
                    return True
            # Menu item click → file chooser
            for name in ("Add photos", "Upload files", "Add files", "Upload from computer"):
                try:
                    item = page.get_by_role("menuitem", name=name)
                    if item.count() == 0:
                        item = page.get_by_text(name, exact=False)
                    if item.count() == 0:
                        continue
                    with page.expect_file_chooser(timeout=8000) as fc_info:
                        item.first.click(timeout=5000)
                    fc_info.value.set_files(str(attach_path))
                    page.wait_for_timeout(2500)
                    return True
                except Exception:
                    continue
    except Exception:
        pass

    selectors = (
        "button[aria-label*='Attach' i]",
        "button[aria-label*='Upload' i]",
        "button[aria-label*='Add photos' i]",
        "[data-testid='composer-attach']",
    )
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.count() == 0:
                continue
            with page.expect_file_chooser(timeout=8000) as fc_info:
                loc.click(timeout=5000)
            fc_info.value.set_files(str(attach_path))
            page.wait_for_timeout(2000)
            return True
        except Exception:
            continue
    return False


def _normalize_ai_findings(assessment: dict, page_meta: dict) -> list[dict]:
    """Extract AI-lane findings for platinum scorer (gpt-ai-findings.json)."""
    out: list[dict] = []
    url = str(page_meta.get("url") or "")
    for f in assessment.get("findings") or []:
        if not isinstance(f, dict):
            continue
        rule_id = str(f.get("rule_id") or f.get("ruleId") or "")
        lane = str(f.get("lane") or "").lower()
        if lane == "deterministic" or rule_id.startswith("DET."):
            continue
        principle = str(f.get("principleId") or f.get("principle_id") or rule_id or "AI.PREMIUM.ENTERPRISE_FEEL")
        coverage = str(f.get("deterministicCoverage") or f.get("deterministic_coverage") or "none").lower()
        if coverage == "covered":
            continue
        out.append(
            {
                "principleId": principle,
                "severity": f.get("severity") or "minor",
                "title": f.get("evidence") or f.get("title") or "",
                "evidence": f.get("evidence") or "",
                "guardrail": f.get("axis") or f.get("guardrail") or "ai-judgment",
                "confidence": float(f.get("confidence") or 0.75),
                "deterministicCoverage": coverage or "none",
                "candidateDeterministicRule": f.get("candidateDeterministicRule")
                or f.get("candidate_deterministic_rule")
                or "",
                "url": f.get("url") or url,
                "lane": "ai",
            }
        )
    return out


def _finalize_assessment_for_platinum(assessment: dict, page_meta: dict, cycle_dir: Path) -> dict:
    """Strip authoritative GPT scores; persist AI lane separately."""
    legacy_scores = assessment.pop("scores", None)
    if legacy_scores:
        assessment["_legacy_gpt_scores"] = legacy_scores
    ai_findings = _normalize_ai_findings(assessment, page_meta)
    ai_path = cycle_dir / "gpt-ai-findings.json"
    ai_path.write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "source": assessment.get("_source", "unknown"),
                "findings": ai_findings,
                "legacyGptOverall": (legacy_scores or {}).get("overall"),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    assessment["platinum_scoring"] = True
    return assessment


def assess_with_chatgpt(
    cycle_dir: Path,
    project: str,
    *,
    ai_only: bool = False,
    ux_lane: str | None = None,
) -> dict:
    from playwright.sync_api import sync_playwright

    from forge_lcdl.playwright.connectors.chatgpt import (
        append_repair_to_prompt,
        connect_chatgpt_tab,
        default_cdp_url,
        send_chatgpt_prompt,
    )
    from forge_lcdl.result import Err

    prompt = _build_prompt(cycle_dir, ai_only=ai_only, ux_lane=ux_lane)
    cdp_url = os.environ.get("CDP_URL", default_cdp_url())
    timeout_sec = int(os.environ.get("CHATGPT_TIMEOUT_SEC", "420"))
    screenshot = cycle_dir / "before.png"
    raw_path = cycle_dir / "chatgpt-response.txt"
    require_attach = os.environ.get("REQUIRE_SCREENSHOT_ATTACH", "1") == "1"
    # File upload needs real Playwright locators (selective CDP shim lacks set_input_files).
    os.environ.setdefault("FORGE_LCDL_CDP_SELECTIVE_ATTACH", "0")

    with sync_playwright() as pw:
        attached = connect_chatgpt_tab(pw, cdp_url, project_name=project or None)
        if isinstance(attached, Err):
            raise RuntimeError(attached.error.message)
        session = attached.value
        try:
            ok_attach = _attach_screenshot(session.page, screenshot)
            if require_attach and screenshot.exists() and not ok_attach:
                raise RuntimeError("Failed to attach full-page screenshot to ChatGPT composer")
            sent = send_chatgpt_prompt(session.page, prompt, timeout_sec=timeout_sec, min_response_chars=40)
            if isinstance(sent, Err):
                raise RuntimeError(sent.error.message)
            response_text = sent.value
            raw_path.write_text(response_text + "\n", encoding="utf-8")

            try:
                assessment = _parse_assessment_json(response_text)
            except ValueError as first_err:
                repair = append_repair_to_prompt(
                    prompt,
                    problems=[
                        str(first_err),
                        "Return ONLY one JSON object matching the schema. No markdown fences. Escape quotes in strings.",
                    ],
                    previous_response=response_text[:6000],
                )
                sent2 = send_chatgpt_prompt(
                    session.page, repair, timeout_sec=timeout_sec, min_response_chars=40
                )
                if isinstance(sent2, Err):
                    raise RuntimeError(f"JSON repair failed: {sent2.error.message}") from first_err
                response_text = sent2.value
                raw_path.write_text(response_text + "\n", encoding="utf-8")
                assessment = _parse_assessment_json(response_text)
        finally:
            session.close_tab()

    assessment["_source"] = "chatgpt"
    assessment["_chatgpt_project"] = project
    assessment["_screenshot_attached"] = True
    assessment["_assessed_at"] = datetime.now(timezone.utc).isoformat()
    assessment.pop("_mock", None)
    pack_warnings = validate_findings(assessment.get("findings") or [])
    if pack_warnings:
        assessment["_ruleset_warnings"] = pack_warnings
    return assessment


def main() -> int:
    ap = argparse.ArgumentParser(description="Studio UX ChatGPT assessment")
    ap.add_argument("cycle_dir", type=Path)
    ap.add_argument(
        "--project",
        default=os.environ.get("FM_STUDIO_UX_CHATGPT_PROJECT", "Forge Market"),
    )
    ap.add_argument("--mock", action="store_true", help="Explicit mock only (never used on CDP failure)")
    ap.add_argument(
        "--ai-only",
        action="store_true",
        help="Residual AI assessment after local DET scan/remediation",
    )
    ap.add_argument(
        "--ux-lane",
        choices=sorted(VALID_UX_LANES),
        default=os.environ.get("STUDIO_UX_UX_LANE") or None,
        help="Scoped UX lane assessment (layout|flow|component|polish)",
    )
    args = ap.parse_args()
    cycle_dir = args.cycle_dir.resolve()
    cycle_dir.mkdir(parents=True, exist_ok=True)

    if args.ux_lane and should_skip_lane(cycle_dir, args.ux_lane):
        print(
            json.dumps(
                {
                    "ok": True,
                    "skipped": True,
                    "ux_lane": args.ux_lane,
                    "reason": "no open findings for lane",
                }
            )
        )
        return 0

    if args.mock or os.environ.get("SKIP_GPT_ASSESSMENT") == "1":
        assessment = _mock_assessment(cycle_dir)
        print("[assess-page-gpt] using explicit mock assessment", file=sys.stderr)
    else:
        seed_root = os.environ.get("FM_STUDIO_UX_ASSESSMENT_SEED_ROOT", "").strip()
        seeded = False
        if seed_root:
            page_meta_pre: dict = {}
            page_json_pre = cycle_dir / "page.json"
            if page_json_pre.exists():
                page_meta_pre = json.loads(page_json_pre.read_text(encoding="utf-8"))
            slug = str(page_meta_pre.get("slug") or cycle_dir.parent.name)
            seed_path = Path(seed_root) / "pages" / slug / "iter-001" / "assessment.json"
            if seed_path.is_file():
                assessment = json.loads(seed_path.read_text(encoding="utf-8"))
                assessment["_source"] = f"seed:{assessment.get('_source', 'archive')}"
                assessment["_seed_path"] = str(seed_path)
                assessment.pop("_mock", None)
                print(f"[assess-page-gpt] seeded from {seed_path}", file=sys.stderr)
                seeded = True
        if not seeded:
            print(
                f"[assess-page-gpt] live ChatGPT via CDP project={args.project!r} ai_only={args.ai_only}",
                file=sys.stderr,
            )
            assessment = assess_with_chatgpt(
                cycle_dir,
                args.project,
                ai_only=args.ai_only,
                ux_lane=args.ux_lane,
            )
            if args.ai_only:
                assessment = _filter_ai_lane(assessment)
                assessment["_source"] = "chatgpt-ai-residual"

    assessment_path = cycle_dir / "assessment.json"
    page_meta = {}
    page_json = cycle_dir / "page.json"
    if page_json.exists():
        page_meta = json.loads(page_json.read_text(encoding="utf-8"))

    prior_titles: list[str] = []
    prior_iter = cycle_dir.parent / f"iter-{max(int(cycle_dir.name.split('-')[-1]) - 1, 1):03d}"
    if prior_iter.is_dir() and prior_iter != cycle_dir:
        prior_sugg = prior_iter / "prioritized-suggestions.json"
        if prior_sugg.is_file():
            prior_data = json.loads(prior_sugg.read_text(encoding="utf-8"))
            for item in prior_data.get("suggestions") or []:
                if isinstance(item, dict) and item.get("title"):
                    prior_titles.append(str(item["title"]))
        prior_assess = prior_iter / "assessment.json"
        if prior_assess.is_file():
            prior_assessment = json.loads(prior_assess.read_text(encoding="utf-8"))
            assessment["prior_scores"] = prior_assessment.get("scores") or {}

    max_suggestions = lane_budget(args.ux_lane) if args.ux_lane else MAX_SUGGESTIONS
    validation = validate_suggestions(
        assessment,
        page_meta,
        max_suggestions=max_suggestions,
        prior_suggestion_titles=prior_titles or None,
    )
    if validation["warnings"]:
        assessment["_suggestion_warnings"] = validation["warnings"]
    if validation["suggestions"]:
        assessment["prioritized_suggestions"] = validation["suggestions"]
    if args.ux_lane:
        assessment["_ux_lane"] = args.ux_lane
        if not lane_open_suggestion_cap(assessment, args.ux_lane):
            assessment["prioritized_suggestions"] = []
            assessment.setdefault("_suggestion_warnings", []).append(
                f"lane {args.ux_lane} stop: no open findings for this lane"
            )
        lane_dir = cycle_dir / "lanes" / args.ux_lane
        lane_dir.mkdir(parents=True, exist_ok=True)
        (lane_dir / "assessment.json").write_text(
            json.dumps(assessment, indent=2) + "\n",
            encoding="utf-8",
        )
        merged = {}
        if (cycle_dir / "assessment.json").is_file():
            merged = json.loads((cycle_dir / "assessment.json").read_text(encoding="utf-8"))
        merged_findings = list(merged.get("findings") or [])
        merged_suggestions = list(merged.get("prioritized_suggestions") or [])
        seen_f = {(f.get("rule_id"), f.get("evidence")) for f in merged_findings if isinstance(f, dict)}
        for f in assessment.get("findings") or []:
            if not isinstance(f, dict):
                continue
            key = (f.get("rule_id"), f.get("evidence"))
            if key not in seen_f:
                merged_findings.append(f)
                seen_f.add(key)
        seen_s = {s.get("id") or s.get("title") for s in merged_suggestions if isinstance(s, dict)}
        for s in assessment.get("prioritized_suggestions") or []:
            if not isinstance(s, dict):
                continue
            key = s.get("id") or s.get("title")
            if key not in seen_s:
                merged_suggestions.append(s)
                seen_s.add(key)
        merged["findings"] = merged_findings
        merged["prioritized_suggestions"] = merged_suggestions
        merged["_lanes_assessed"] = sorted(
            set(merged.get("_lanes_assessed") or []) | {args.ux_lane}
        )
        assessment = merged

    platinum_on = os.environ.get("FM_STUDIO_UX_PLATINUM_SCORE", "1") != "0"
    if platinum_on:
        assessment = _finalize_assessment_for_platinum(assessment, page_meta, cycle_dir)

    emit_info = emit_pdca_prompts(
        assessment,
        cycle_dir,
        page_meta,
        clear_existing=not args.ai_only,
        prompts_subdir="pdca-prompts-ai" if args.ai_only else "pdca-prompts",
        rank_offset=0,
    )
    if args.ai_only:
        ai_path = cycle_dir / "ai-assessment.json"
        ai_path.write_text(json.dumps(assessment, indent=2) + "\n", encoding="utf-8")
    if assessment.get("functionality_summary"):
        (cycle_dir / "functionality-summary.json").write_text(
            json.dumps(assessment["functionality_summary"], indent=2) + "\n",
            encoding="utf-8",
        )
    assessment_path.write_text(json.dumps(assessment, indent=2) + "\n", encoding="utf-8")
    pdca_path = cycle_dir / "pdca-prompt.md"
    summary = assessment.get("changes_summary", "")
    if summary:
        (cycle_dir / "changes-summary.md").write_text(summary + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "source": assessment.get("_source", "unknown"),
                "assessment_path": str(assessment_path),
                "pdca_prompt_path": str(pdca_path),
                "pdca_suggestion_count": emit_info.get("count", 0),
                "pdca_prompt_paths": emit_info.get("prompt_paths", []),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
