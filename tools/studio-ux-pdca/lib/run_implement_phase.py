#!/usr/bin/env python3
"""Run Studio UX implement phase for one implement-job.json."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent
TOOL_DIR = LIB.parent
sys.path.insert(0, str(LIB))

from implement_job import (  # noqa: E402
    build_implement_result,
    load_implement_job,
    write_implement_result,
)
from matrix_messages import (  # noqa: E402
    WORKCELL_IMPLEMENTATION,
    build_handoff_ack_message,
    build_implement_done_message,
    build_implement_done_image_caption,
    build_implement_start_message,
    build_improvement_essence,
    build_progress_message,
    element_operator_mode_enabled,
    scope_title_from_plan,
    write_implement_essence,
)
from matrix_compare_image import after_shot_path, compare_output_path  # noqa: E402
from run_consumer_gates import (  # noqa: E402
    advance_page_queue_if_passed,
    merge_gate_flags_into_scores,
    run_consumer_gates,
)
from split_campaign import page_all_ranks_passed  # noqa: E402
from studio_health import ensure_studio_healthy  # noqa: E402

ROOT = TOOL_DIR
sys.path.insert(0, str(ROOT))
from matrix_send_body import notify_implement_done_with_compare, notify_implement_event  # noqa: E402


def _run(cmd: list[str], *, cwd: Path | None = None) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, out


def run_implement(job_path: Path, *, paper: bool = True, skip_gates: bool = False) -> dict:
    job = load_implement_job(job_path)
    cycle_dir = Path(job["cycle_dir"])
    repo_root = Path(job["repo_root"])
    plan_path = Path(job["plan_path"])
    consumer_id = job["consumer_id"]
    page_slug = job["page_slug"]
    job_id = job["job_id"]
    iteration = int(job.get("iteration", 1))
    campaign_id = job.get("campaign_id", "")
    job_rank = int(job.get("rank", 1))
    job_total = int(job.get("total", 1))
    operator_mode = element_operator_mode_enabled()
    scope_title = scope_title_from_plan(plan_path)
    pdca_path = cycle_dir / str(job.get("plan_source") or "")
    if not pdca_path.is_file():
        pdca_path = None
    improvement_essence = build_improvement_essence(scope_title=scope_title, pdca_path=pdca_path)
    if improvement_essence:
        write_implement_essence(cycle_dir, improvement_essence, implement_rank=job_rank)

    plan_source = str(job.get("plan_source") or job_path.name)
    ack_files: list[tuple[str, Path]] = [
        ("job", job_path.resolve()),
        ("cycle_dir", cycle_dir.resolve()),
    ]
    if plan_path.is_file():
        ack_files.append(("plan", plan_path.resolve()))
    pdca_src = job.get("plan_source")
    if pdca_src:
        ack_files.append(("pdca_prompt", (cycle_dir / pdca_src).resolve()))
    ack_body = build_handoff_ack_message(
        consumer_id=consumer_id,
        workcell=WORKCELL_IMPLEMENTATION,
        ref=str(job_path.resolve()),
        detail=f"job `{job_id}` · `{page_slug}` · **{job_rank}/{job_total}**",
        files=ack_files,
    )
    notify_implement_event(cycle_dir, event="handoff-ack", body=ack_body, paper=paper)

    start_body = build_implement_start_message(
        consumer_id=consumer_id,
        page_slug=page_slug,
        job_id=job_id,
        rank=int(job["rank"]),
        total=int(job["total"]),
        model=job.get("model", "composer-2.5"),
        operator_mode=operator_mode,
        scope_title=scope_title,
    )
    notify_implement_event(cycle_dir, event="implement-start", body=start_body, paper=paper)

    cursor_applied = False
    agent_log = ""
    skip_cursor = os.environ.get("SKIP_CURSOR_AGENT") == "1"
    if not skip_cursor and plan_path.is_file():
        env = os.environ.copy()
        env["STUDIO_UX_SUGGESTION_RANK"] = str(job["rank"])
        env["STUDIO_UX_SUGGESTION_TOTAL"] = str(job["total"])
        env["FORGE_STUDIO_UX_CURSOR_MODEL"] = job.get("model", "composer-2.5")
        proc = subprocess.run(
            ["bash", str(TOOL_DIR / "run-cursor-pdca.sh"), str(repo_root), str(plan_path), str(cycle_dir)],
            env=env,
            capture_output=True,
            text=True,
        )
        agent_log = (proc.stdout or "") + (proc.stderr or "")
        cursor_applied = proc.returncode == 0
    elif skip_cursor:
        cursor_applied = False
        agent_log = "SKIP_CURSOR_AGENT=1"

    # Consumer build hook via subprocess if hooks exist
    from run_consumer_gates import _consumer_hooks_dir, resolve_manifest_path

    manifest = resolve_manifest_path(repo_root=repo_root, cycle_dir=cycle_dir)
    hooks_dir = _consumer_hooks_dir(repo_root, manifest)
    if hooks_dir is not None:
        payload = json.dumps({"repo_root": str(repo_root)})
        subprocess.run(
            [
                sys.executable,
                "-c",
                "import consumer_hooks, json, sys; consumer_hooks.run_hook('build_and_restart', json.loads(sys.argv[1]))",
                payload,
            ],
            cwd=hooks_dir,
            env={**os.environ, "PYTHONPATH": str(hooks_dir)},
            capture_output=True,
            text=True,
        )

    page_json = cycle_dir / "page.json"
    studio_url = os.environ.get("FM_STUDIO_BASE_URL", "http://127.0.0.1:9792")
    if page_json.is_file():
        if not ensure_studio_healthy(repo_root=repo_root, base_url=studio_url):
            print(
                f"[studio-ux-pdca] Studio not healthy on {studio_url} before after-capture for {page_slug}",
                file=sys.stderr,
            )
        cap_rc, cap_out = _run(
            ["node", str(TOOL_DIR / "capture-page.mjs"), studio_url, str(page_json), str(cycle_dir), "--mode", "after"]
        )
        if cap_rc != 0:
            print(
                f"[studio-ux-pdca] after capture failed for {page_slug} (rc={cap_rc}): {cap_out[-2000:]}",
                file=sys.stderr,
            )
        after_png = cycle_dir / "after.png"
        if after_png.is_file():
            shutil.copy2(after_png, cycle_dir / f"after-r{job_rank:02d}.png")
        after_vp = cycle_dir / "after-viewport.png"
        if after_vp.is_file():
            shutil.copy2(after_vp, cycle_dir / f"after-r{job_rank:02d}-viewport.png")
        if os.environ.get("FM_STUDIO_UX_PLATINUM_SCORE", "1") != "0":
            _run(
                [
                    "node",
                    str(TOOL_DIR / "audit-pdca-page.mjs"),
                    str(cycle_dir),
                    studio_url,
                    str(repo_root),
                    "--phase",
                    "after",
                ]
            )
        _run(["node", str(TOOL_DIR / "score-page.mjs"), str(cycle_dir)])
        if os.environ.get("FM_STUDIO_UX_PLATINUM_SCORE", "1") != "0":
            _run(["node", str(TOOL_DIR / "score-studio-platinum.mjs"), str(cycle_dir), "--phase", "after"])

    gates_passed = True
    gates: dict = {}
    scores: dict = {}
    scores_path = cycle_dir / "scores.json"
    gates_path = cycle_dir / "gates.json"

    if not skip_gates and scores_path.is_file():
        gating_body = build_progress_message(
            consumer_id=consumer_id,
            page_slug=page_slug,
            iteration=iteration,
            status="gating",
            detail="Score + pytest / Playwright / dual-wiki",
            campaign_id=campaign_id,
            workcell=WORKCELL_IMPLEMENTATION,
        )
        notify_implement_event(cycle_dir, event="implement-gating", body=gating_body, paper=paper)

        hook_result = run_consumer_gates(
            repo_root=repo_root,
            cycle_dir=cycle_dir,
            page_slug=page_slug,
            iteration=iteration,
        )
        scores = merge_gate_flags_into_scores(scores_path, hook_result)

        thresholds = os.environ.get(
            "FM_STUDIO_UX_THRESHOLDS",
            '{"overall":75,"improvement_delta":10,"absolute_pass":85}',
        )
        gate_rc, _ = _run(
            ["node", str(LIB / "gates.mjs"), str(scores_path), str(gates_path), "--thresholds", thresholds]
        )
        if gates_path.is_file():
            gates = json.loads(gates_path.read_text(encoding="utf-8"))
            gates_passed = bool(gates.get("gates", {}).get("passed", False))
        else:
            gates_passed = gate_rc == 0

        advance_page_queue_if_passed(
            cycle_dir=cycle_dir,
            page_slug=page_slug,
            iteration=iteration,
            gates_passed=page_all_ranks_passed(cycle_dir),
            repo_root=repo_root,
        )
    elif scores_path.is_file():
        scores = json.loads(scores_path.read_text(encoding="utf-8"))
        if gates_path.is_file():
            gates = json.loads(gates_path.read_text(encoding="utf-8"))
            gates_passed = bool(gates.get("gates", {}).get("passed", True))

    gate_flags = gates.get("gates", gates) if isinstance(gates, dict) else {}
    status = "succeeded" if gates_passed else "failed"
    if skip_cursor and paper:
        status = "skipped" if not cursor_applied else status

    result = build_implement_result(
        job_id=job_id,
        status=status,
        gates_passed=gates_passed,
        scores=scores,
        gates=gate_flags if isinstance(gate_flags, dict) else {},
        cursor_applied=cursor_applied,
        agent_log_path=str(cycle_dir / "cursor-agent.log"),
        summary=f"Implement rank {job['rank']}/{job['total']} — {status}",
        source="paper" if paper else "worker",
    )
    write_implement_result(cycle_dir, result, rank=job_rank)

    artifact_paths: list[tuple[str, Path]] = [
        ("result", (cycle_dir / f"implement-result-r{job_rank:02d}.json").resolve()),
    ]
    after_rank = cycle_dir / f"after-r{job_rank:02d}.png"
    if after_rank.is_file():
        artifact_paths.append(("after_screenshot", after_rank.resolve()))
    compare_rank = compare_output_path(cycle_dir, implement_rank=job_rank)
    if compare_rank.is_file():
        artifact_paths.append(("compare_image", compare_rank.resolve()))
    before_path = cycle_dir / "before.png"
    if before_path.is_file():
        artifact_paths.append(("before_screenshot", before_path.resolve()))

    done_body = build_implement_done_message(
        consumer_id=consumer_id,
        page_slug=page_slug,
        job_id=job_id,
        passed=gates_passed,
        scores=scores,
        gates=gate_flags if isinstance(gate_flags, dict) else {},
        summary=result["summary"],
        mention_operator=not gates_passed,
        operator_mode=operator_mode,
        scope_title=scope_title,
        rank=job_rank,
        total=job_total,
        artifact_paths=artifact_paths,
        improvement_essence=improvement_essence,
    )
    image_caption = build_implement_done_image_caption(
        done_body,
        page_slug=page_slug,
        implement_rank=job_rank,
        implement_total=job_total,
    )
    notify_implement_done_with_compare(
        cycle_dir,
        consumer_id=consumer_id,
        page_slug=page_slug,
        campaign_id=campaign_id,
        iteration=iteration,
        paper=paper,
        rank=job_rank,
        total=job_total,
        done_body=done_body,
        image_caption=image_caption,
        improvement_essence=improvement_essence,
    )
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Studio UX implement phase")
    ap.add_argument("--job-path", required=True)
    ap.add_argument("--paper", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--skip-gates", action="store_true")
    args = ap.parse_args()
    result = run_implement(Path(args.job_path), paper=args.paper, skip_gates=args.skip_gates)
    print(json.dumps({"ok": True, "result": result}))
    return 0 if result.get("status") in {"succeeded", "skipped"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
