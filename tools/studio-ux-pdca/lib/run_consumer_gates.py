#!/usr/bin/env python3
"""Run consumer pytest / Playwright / dual-wiki gates and merge into scores.json."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]


def resolve_campaign_dir(cycle_dir: Path) -> Path | None:
    try:
        if cycle_dir.parents[1].name == "pages":
            return cycle_dir.parents[2]
    except IndexError:
        pass
    return None


def resolve_manifest_path(*, repo_root: Path, cycle_dir: Path) -> Path:
    campaign_dir = resolve_campaign_dir(cycle_dir)
    if campaign_dir:
        snap = campaign_dir / "manifest-snapshot.yaml"
        if snap.is_file():
            return snap
    default = repo_root / "scripts/fm-studio-ux-pdca/pages.manifest.yaml"
    if default.is_file():
        return default
    env_manifest = os.environ.get("FM_STUDIO_UX_MANIFEST_PATH", "").strip()
    if env_manifest:
        return Path(env_manifest)
    return default


def manifest_page_flags(manifest_path: Path, page_slug: str) -> dict[str, Any]:
    if not manifest_path.is_file() or yaml is None:
        return {"requires_dual_wiki_gate": False}
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    for page in data.get("pages") or []:
        if page.get("slug") == page_slug:
            return {
                "requires_dual_wiki_gate": bool(page.get("requires_dual_wiki_gate")),
                "playwright_test_glob": page.get("playwright_test_glob") or "",
            }
    return {"requires_dual_wiki_gate": False}


def _consumer_hooks_dir(repo_root: Path, manifest_path: Path | None = None) -> Path | None:
    env_dir = os.environ.get("FM_STUDIO_UX_HOOKS_DIR", "").strip()
    if env_dir:
        hooks = Path(env_dir).expanduser().resolve() / "consumer_hooks.py"
        if hooks.is_file():
            return hooks.parent
    if manifest_path and manifest_path.is_file():
        hooks = manifest_path.parent / "consumer_hooks.py"
        if hooks.is_file():
            return hooks.parent
    hooks = repo_root / "scripts/fm-studio-ux-pdca/consumer_hooks.py"
    return hooks.parent if hooks.is_file() else None


def run_consumer_gates(
    *,
    repo_root: Path,
    cycle_dir: Path,
    page_slug: str,
    manifest_path: Path | None = None,
    iteration: int = 1,
) -> dict[str, Any]:
    """Invoke consumer_hooks.run_gates and return hook payload."""
    manifest = manifest_path or resolve_manifest_path(repo_root=repo_root, cycle_dir=cycle_dir)
    flags = manifest_page_flags(manifest, page_slug)
    payload = {
        "page_slug": page_slug,
        "cycle_dir": str(cycle_dir),
        "repo_root": str(repo_root),
        "requires_dual_wiki_gate": flags.get("requires_dual_wiki_gate", False),
    }
    hooks_dir = _consumer_hooks_dir(repo_root, manifest)
    if hooks_dir is None:
        return {
            "ok": True,
            "pytest_ok": True,
            "playwright_ok": True,
            "dual_wiki_ok": True,
            "skipped": "no consumer_hooks.py",
        }

    env = {**os.environ, "PYTHONPATH": str(hooks_dir)}
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import consumer_hooks, json, sys; print(json.dumps(consumer_hooks.run_hook('run_gates', json.loads(sys.argv[1]))))",
            json.dumps(payload),
        ],
        cwd=hooks_dir,
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 and not (proc.stdout or "").strip():
        return {
            "ok": False,
            "pytest_ok": False,
            "playwright_ok": False,
            "dual_wiki_ok": not flags.get("requires_dual_wiki_gate"),
            "output": (proc.stdout or "") + (proc.stderr or ""),
        }
    try:
        result = json.loads((proc.stdout or "").strip() or "{}")
    except json.JSONDecodeError:
        result = {
            "ok": False,
            "pytest_ok": False,
            "playwright_ok": False,
            "dual_wiki_ok": not flags.get("requires_dual_wiki_gate"),
            "output": (proc.stdout or "") + (proc.stderr or ""),
        }
    if not isinstance(result, dict):
        result = {"ok": False, "pytest_ok": False, "playwright_ok": False}
    persist_gates_hook(cycle_dir, result)
    return result


def persist_gates_hook(cycle_dir: Path, hook_result: dict[str, Any]) -> Path:
    path = cycle_dir / "gates-hook.json"
    payload = {
        "schema": "forge.studio_ux_gates_hook.v1",
        **hook_result,
        "updated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def merge_gate_flags_into_scores(scores_path: Path, hook_result: dict[str, Any]) -> dict[str, Any]:
    scores = json.loads(scores_path.read_text(encoding="utf-8"))
    scores["pytest_ok"] = bool(hook_result.get("pytest_ok", True))
    scores["playwright_ok"] = bool(hook_result.get("playwright_ok", True))
    scores["dual_wiki_ok"] = bool(hook_result.get("dual_wiki_ok", True))
    scores_path.write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")
    return scores


def advance_page_queue_if_passed(
    *,
    cycle_dir: Path,
    page_slug: str,
    iteration: int,
    gates_passed: bool,
    repo_root: Path,
) -> None:
    campaign_dir = resolve_campaign_dir(cycle_dir)
    manifest = resolve_manifest_path(repo_root=repo_root, cycle_dir=cycle_dir)
    hooks_dir = _consumer_hooks_dir(repo_root, manifest)
    if campaign_dir is None or hooks_dir is None:
        return
    payload = {
        "campaign_dir": str(campaign_dir),
        "page_slug": page_slug,
        "iteration": iteration,
        "gates_passed": gates_passed,
    }
    env = {**os.environ, "PYTHONPATH": str(hooks_dir)}
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import consumer_hooks, json, sys; consumer_hooks.run_hook('advance_page_queue', json.loads(sys.argv[1]))",
            json.dumps(payload),
        ],
        cwd=hooks_dir,
        env=env,
        capture_output=True,
        text=True,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Run consumer gates for one Studio UX cycle")
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--cycle-dir", required=True)
    ap.add_argument("--page-slug", required=True)
    ap.add_argument("--manifest-path", default="")
    ap.add_argument("--iteration", type=int, default=1)
    ap.add_argument("--scores-path", default="")
    args = ap.parse_args()
    repo_root = Path(args.repo_root).resolve()
    cycle_dir = Path(args.cycle_dir).resolve()
    scores_path = Path(args.scores_path).resolve() if args.scores_path else cycle_dir / "scores.json"
    manifest = Path(args.manifest_path).resolve() if args.manifest_path else None

    hook = run_consumer_gates(
        repo_root=repo_root,
        cycle_dir=cycle_dir,
        page_slug=args.page_slug,
        manifest_path=manifest,
        iteration=args.iteration,
    )
    if scores_path.is_file():
        merge_gate_flags_into_scores(scores_path, hook)
    print(json.dumps({"ok": True, "hook": hook, "scores_path": str(scores_path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
