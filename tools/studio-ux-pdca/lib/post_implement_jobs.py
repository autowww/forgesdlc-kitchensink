#!/usr/bin/env python3
"""Post IMPLEMENT? jobs after Studio UX analysis (split workcell handoff)."""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent
sys.path.insert(0, str(LIB))

from implement_job import build_implement_job, write_implement_job  # noqa: E402
from matrix_live import matrix_live_configured  # noqa: E402
from matrix_messages import (  # noqa: E402
    WORKCELL_IMPLEMENTATION,
    WORKCELL_UX_IMPROVER,
    build_analysis_done_message,
    build_assessment_brief_message,
    build_handoff_message,
    build_implement_question_message,
    element_operator_mode_enabled,
    load_json,
    scope_title_from_plan,
    short_cycle_ref,
)
from suggestion_approval import filter_plan_paths, load_suggestions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from matrix_send_body import notify_implement_event  # noqa: E402


def _approved_plan_paths(cycle_dir: Path) -> list[Path]:
    prompts_dir = cycle_dir / "pdca-prompts"
    if not prompts_dir.is_dir():
        legacy = cycle_dir / "pdca-prompt.md"
        return [legacy] if legacy.is_file() else []
    paths = sorted(Path(p) for p in glob.glob(str(prompts_dir / "*.md")))
    manifest = cycle_dir / "approval-manifest.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        ranks = data.get("approved_ranks") or []
        if data.get("decision") == "none":
            return []
        if ranks:
            return [Path(p) for p in filter_plan_paths([str(p) for p in paths], ranks)]
    return paths


def _scope_title_from_excerpt(excerpt: str) -> str:
    match = re.search(r"Implement \*\*only\*\* this ranked change: \*\*(.+?)\*\*", excerpt)
    return match.group(1) if match else ""


def post_jobs(args: argparse.Namespace) -> list[Path]:
    cycle_dir = Path(args.cycle_dir).resolve()
    repo_root = Path(args.repo_root).resolve()
    plan_dir = repo_root / ".cursor/plans/studio-ux-pdca"
    plan_dir.mkdir(parents=True, exist_ok=True)
    sources = _approved_plan_paths(cycle_dir)
    if not sources:
        return []

    mode = args.mode or os.environ.get("FM_STUDIO_UX_MODE", "auto")
    mention = mode == "interactive"
    total = len(sources)
    job_paths: list[Path] = []
    cycle_ref = short_cycle_ref(cycle_dir)
    split_mode = os.environ.get("FM_STUDIO_UX_SPLIT_MODE") == "1"
    dispatch_implement = os.environ.get("FM_STUDIO_UX_DISPATCH_IMPLEMENT") == "1"
    compact = os.environ.get("STUDIO_UX_IMPLEMENT_COMPACT_ELEMENT", "1" if split_mode else "0") == "1"
    operator_mode = element_operator_mode_enabled(split_mode=split_mode) and not mention
    live = not args.paper and matrix_live_configured()

    page_meta = load_json(cycle_dir / "page.json")

    for rank, src in enumerate(sources, 1):
        plan_base = src.stem
        plan_path = plan_dir / f"{args.page_slug}-{plan_base}.plan.md"
        plan_path.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        suggestion_meta = {}
        sugg_path = cycle_dir / "prioritized-suggestions.json"
        if sugg_path.is_file():
            sugg_data = json.loads(sugg_path.read_text(encoding="utf-8"))
            for item in sugg_data.get("suggestions") or []:
                if int(item.get("rank") or 0) == rank:
                    suggestion_meta = item
                    break
        job = build_implement_job(
            forge_run_id=args.forge_run_id,
            consumer_id=args.consumer_id,
            campaign_id=args.campaign_id,
            page_slug=args.page_slug,
            iteration=args.iteration,
            rank=rank,
            total=total,
            repo_root=repo_root,
            cycle_dir=cycle_dir,
            plan_path=plan_path,
            plan_source=str(src.relative_to(cycle_dir)) if str(src).startswith(str(cycle_dir)) else str(src),
            model=os.environ.get("FORGE_STUDIO_UX_CURSOR_MODEL", "composer-2.5"),
            mode="paper" if args.paper else mode,
            mention_operator=mention,
            ux_lane=suggestion_meta.get("ux_lane") or suggestion_meta.get("implementation_phase"),
        )
        job_path = cycle_dir / f"implement-job-r{rank:02d}.json"
        job_path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
        job_paths.append(job_path)

    if not job_paths:
        return []

    manifest = {
        "schema": "forge.studio_ux_implement_jobs.v1",
        "jobs": [str(p) for p in job_paths],
        "latest": str(job_paths[-1]),
    }
    (cycle_dir / "implement-jobs.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    write_implement_job(cycle_dir, json.loads(job_paths[0].read_text(encoding="utf-8")))

    if operator_mode:
        brief_body = build_assessment_brief_message(
            consumer_id=args.consumer_id,
            page_slug=args.page_slug,
            campaign_id=args.campaign_id,
            cycle_dir=cycle_dir,
            page_title=str(page_meta.get("title") or ""),
            page_path=str(page_meta.get("path") or ""),
            purpose=str(page_meta.get("purpose") or ""),
        )
        notify_implement_event(
            cycle_dir,
            event="assessment-brief",
            body=brief_body,
            paper=not live,
        )
        if split_mode:
            analysis_body = build_analysis_done_message(
                consumer_id=args.consumer_id,
                page_slug=args.page_slug,
                campaign_id=args.campaign_id,
                job_count=len(job_paths),
                cycle_ref=cycle_ref,
                operator_mode=True,
            )
            notify_implement_event(
                cycle_dir,
                event="analysis-done",
                body=analysis_body,
                paper=not live,
            )
            handoff_files: list[tuple[str, Path]] = [
                ("manifest", cycle_dir / "implement-jobs.json"),
                ("cycle_dir", cycle_dir),
            ]
            for rank, job_path in enumerate(job_paths, 1):
                handoff_files.append((f"job-r{rank:02d}", job_path))
                job = json.loads(job_path.read_text(encoding="utf-8"))
                plan = job.get("plan_path")
                if plan:
                    handoff_files.append((f"plan-r{rank:02d}", Path(plan)))
                src = job.get("plan_source")
                if src:
                    handoff_files.append((f"pdca-r{rank:02d}", cycle_dir / src))
            handoff_body = build_handoff_message(
                consumer_id=args.consumer_id,
                from_workcell=WORKCELL_UX_IMPROVER,
                to_workcell=WORKCELL_IMPLEMENTATION,
                campaign_id=args.campaign_id,
                ref=str(cycle_dir.resolve()),
                detail=f"Page: `{args.page_slug}` · **{len(job_paths)}** implement job(s)",
                files=handoff_files,
            )
            notify_implement_event(
                cycle_dir,
                event="handoff",
                body=handoff_body,
                paper=not live,
            )
    else:
        for rank, (src, job_path) in enumerate(zip(sources, job_paths, strict=True), 1):
            job = json.loads(job_path.read_text(encoding="utf-8"))
            excerpt = src.read_text(encoding="utf-8")
            from implement_job import truncate_text

            excerpt, _ = truncate_text(excerpt)
            scope_title = _scope_title_from_excerpt(excerpt) or scope_title_from_plan(
                Path(job.get("plan_path") or "")
            )
            body = build_implement_question_message(
                consumer_id=args.consumer_id,
                page_slug=args.page_slug,
                campaign_id=args.campaign_id,
                job=job,
                plan_excerpt=excerpt,
                cycle_ref=cycle_ref,
                mention_operator=mention,
                split_mode=split_mode,
                dispatch_implement=dispatch_implement,
                compact=compact,
                scope_title=scope_title,
                operator_mode=False,
            )
            notify_result = notify_implement_event(
                cycle_dir,
                event="implement-question",
                body=body,
                paper=not live,
                meta={"job_id": job["job_id"]},
            )
            event_id = notify_result.get("event_id")
            if event_id:
                job["thread_event_id"] = event_id
                job_path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
        if split_mode:
            analysis_body = build_analysis_done_message(
                consumer_id=args.consumer_id,
                page_slug=args.page_slug,
                campaign_id=args.campaign_id,
                job_count=len(job_paths),
                cycle_ref=cycle_ref,
                operator_mode=False,
            )
            notify_implement_event(
                cycle_dir,
                event="analysis-done",
                body=analysis_body,
                paper=not live,
            )
            handoff_files: list[tuple[str, Path]] = [
                ("manifest", cycle_dir / "implement-jobs.json"),
                ("cycle_dir", cycle_dir),
            ]
            for rank, job_path in enumerate(job_paths, 1):
                handoff_files.append((f"job-r{rank:02d}", job_path))
                job = json.loads(job_path.read_text(encoding="utf-8"))
                plan = job.get("plan_path")
                if plan:
                    handoff_files.append((f"plan-r{rank:02d}", Path(plan)))
                src = job.get("plan_source")
                if src:
                    handoff_files.append((f"pdca-r{rank:02d}", cycle_dir / src))
            handoff_body = build_handoff_message(
                consumer_id=args.consumer_id,
                from_workcell=WORKCELL_UX_IMPROVER,
                to_workcell=WORKCELL_IMPLEMENTATION,
                campaign_id=args.campaign_id,
                ref=str(cycle_dir.resolve()),
                detail=f"Page: `{args.page_slug}` · **{len(job_paths)}** implement job(s)",
                files=handoff_files,
            )
            notify_implement_event(
                cycle_dir,
                event="handoff",
                body=handoff_body,
                paper=not live,
            )

    return job_paths


def main() -> int:
    ap = argparse.ArgumentParser(description="Post Studio UX implement jobs after analysis")
    ap.add_argument("--cycle-dir", required=True)
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--consumer-id", required=True)
    ap.add_argument("--campaign-id", required=True)
    ap.add_argument("--page-slug", required=True)
    ap.add_argument("--iteration", type=int, default=1)
    ap.add_argument("--forge-run-id", default="frun_studio_ux_local")
    ap.add_argument("--mode", default="")
    ap.add_argument("--paper", action="store_true")
    args = ap.parse_args()
    paths = post_jobs(args)
    print(json.dumps({"ok": True, "job_paths": [str(p) for p in paths], "count": len(paths)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
