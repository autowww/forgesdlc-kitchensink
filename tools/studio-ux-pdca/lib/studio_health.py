"""Ensure consumer Studio is up before capture/scoring during implement phase."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def studio_health_ok(base_url: str, *, timeout_s: float = 2.0) -> bool:
    for suffix in ("/health", "/api/health"):
        url = f"{base_url.rstrip('/')}{suffix}"
        try:
            with urllib.request.urlopen(url, timeout=timeout_s) as resp:
                body = resp.read().decode("utf-8", errors="replace")
            if resp.status != 200:
                continue
            if suffix == "/api/health":
                try:
                    data = json.loads(body)
                except json.JSONDecodeError:
                    continue
                return bool(data.get("ok", True))
            return body.strip() != ""
        except (urllib.error.URLError, OSError, ValueError):
            continue
    return False


def _consumer_hooks_dir(repo_root: Path) -> Path | None:
    env_dir = os.environ.get("FM_STUDIO_UX_HOOKS_DIR", "").strip()
    if env_dir:
        hooks = Path(env_dir).expanduser().resolve() / "consumer_hooks.py"
        if hooks.is_file():
            return hooks.parent
    for rel in (
        "scripts/a11y-studio-ux-pdca/consumer_hooks.py",
        "scripts/fm-studio-ux-pdca/consumer_hooks.py",
    ):
        hooks = repo_root / rel
        if hooks.is_file():
            return hooks.parent
    return None


def _run_consumer_hook(repo_root: Path, hook: str, payload: dict) -> dict:
    hooks_dir = _consumer_hooks_dir(repo_root)
    if hooks_dir is None:
        return {"ok": False, "skipped": True}
    hooks_file = hooks_dir / "consumer_hooks.py"
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import consumer_hooks, json, sys; print(json.dumps(consumer_hooks.run_hook(sys.argv[1], json.loads(sys.argv[2]))))",
            hook,
            json.dumps(payload),
        ],
        cwd=hooks_dir,
        env={**os.environ, "PYTHONPATH": str(hooks_dir)},
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return {"ok": False, "output": (proc.stdout or "") + (proc.stderr or "")}
    try:
        return json.loads((proc.stdout or "").strip() or "{}")
    except json.JSONDecodeError:
        return {"ok": False, "output": proc.stdout}


def _start_script(repo_root: Path) -> Path | None:
    for rel in (
        "scripts/start-a11y-studio.sh",
        "scripts/start-market-studio.sh",
        "scripts/start-studio.sh",
    ):
        candidate = repo_root / rel
        if candidate.is_file():
            return candidate
    env_script = os.environ.get("FM_STUDIO_UX_START_SCRIPT", "").strip()
    if env_script:
        path = Path(env_script).expanduser()
        if path.is_file():
            return path
    return None


def ensure_studio_healthy(
    *,
    repo_root: Path,
    base_url: str | None = None,
    wait_attempts: int = 45,
    wait_delay_s: float = 1.0,
) -> bool:
    """Return True when Studio /health responds. Start server-only when down."""
    url = (base_url or os.environ.get("FM_STUDIO_BASE_URL") or "http://127.0.0.1:9792").strip()
    if studio_health_ok(url):
        return True

    os.environ.setdefault("FM_STUDIO_UX_SKIP_RESTART", "1")
    hook_result = _run_consumer_hook(repo_root, "build_and_restart", {"repo_root": str(repo_root)})
    if hook_result.get("studio_healthy"):
        return True

    start = _start_script(repo_root)
    if start is not None:
        subprocess.Popen(
            ["bash", str(start), "--server-only"],
            cwd=repo_root,
            env={**os.environ},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    for _ in range(wait_attempts):
        if studio_health_ok(url):
            return True
        time.sleep(wait_delay_s)
    return False
