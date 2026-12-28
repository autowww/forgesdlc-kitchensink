#!/usr/bin/env bash
# Implement-only Studio UX step from implement-job.json.
set -euo pipefail
TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BRIDGE_ENV="${FORGE_CURSOR_BRIDGE_ENV:-$HOME/Code/forge-cursor-bridge/.env}"
if [[ -f "$BRIDGE_ENV" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$BRIDGE_ENV"
  set +a
fi
export FORGE_STUDIO_UX_CURSOR_MODEL="${FORGE_STUDIO_UX_CURSOR_MODEL:-${AGENT_MODEL:-composer-2.5}}"
if [[ -n "${CURSOR_API_KEY:-}" ]]; then
  export SKIP_CURSOR_AGENT="${SKIP_CURSOR_AGENT:-0}"
fi
JOB_PATH="${1:-}"
shift || true
PAPER=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    --live) PAPER=0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done
[[ -n "$JOB_PATH" && -f "$JOB_PATH" ]] || {
  echo "usage: $0 <implement-job.json> [--live]" >&2
  exit 1
}
ARGS=(--job-path "$JOB_PATH")
[[ "$PAPER" -eq 1 ]] && ARGS+=(--paper)
python3 "$TOOL_DIR/lib/run_implement_phase.py" "${ARGS[@]}"
