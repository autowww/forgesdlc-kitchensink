#!/usr/bin/env bash
# Studio UX remediation — up to N passes per page until gates pass (Matrix-visible full PDCA loop).
#
# Usage:
#   ./run-studio-ux-remediation-campaign.sh <consumer_repo> <manifest_path> [options]
#
# Options:
#   --campaign-id ID
#   --max-passes N          Per-page iteration cap (default: 5)
#   --page-slug SLUG        Repeatable page filter
#   --dry-run
#
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${1:-}"
MANIFEST_REL="${2:-}"
shift 2 || true

CAMPAIGN_ID=""
MAX_PASSES="${FM_STUDIO_UX_MAX_ITERATIONS_PER_PAGE:-5}"
DRY_RUN=0
PAGE_SLUGS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --campaign-id) CAMPAIGN_ID="${2:-}"; shift ;;
    --max-passes|--max-iterations-per-page) MAX_PASSES="${2:-5}"; shift ;;
    --page-slug) PAGE_SLUGS+=("${2:-}"); shift ;;
    --dry-run) DRY_RUN=1 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done

[[ -n "$REPO_ROOT" && -n "$MANIFEST_REL" ]] || {
  echo "usage: $0 <consumer_repo> <manifest_path> [--campaign-id ID] [--max-passes N] [--page-slug SLUG]..." >&2
  exit 2
}

REPO_ROOT="$(cd "$REPO_ROOT" && pwd)"
MANIFEST_PATH="$REPO_ROOT/$MANIFEST_REL"
[[ -f "$MANIFEST_PATH" ]] || { echo "manifest not found: $MANIFEST_PATH" >&2; exit 1; }

BRIDGE_ENV="${FORGE_CURSOR_BRIDGE_ENV:-$HOME/Code/forge-cursor-bridge/.env}"
if [[ -f "$BRIDGE_ENV" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$BRIDGE_ENV"
  set +a
fi
if [[ -f "${BRIDGE_ENV%.env}.matrix" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${BRIDGE_ENV%.env}.matrix"
  set +a
fi

CONSUMER_ID="$(python3 -c "import yaml; print((yaml.safe_load(open('$MANIFEST_PATH')) or {}).get('consumer_id','forge-market'))")"
[[ -n "$CAMPAIGN_ID" ]] || CAMPAIGN_ID="${CONSUMER_ID}-ux-remediation-$(date -u +%Y%m%dT%H%M%SZ)"

export FM_STUDIO_UX_MATRIX_ROOM_ID="${FM_STUDIO_UX_MATRIX_ROOM_ID:-!XpWhlVkoxnjDQHvYlX:matrix.forgedc.net}"
export FM_STUDIO_UX_PHASE=full
export FM_STUDIO_UX_PLATINUM_SCORE=1
export FORGE_UX_AI_MERGE_INTO_SCORE=1
export FM_STUDIO_UX_SPLIT_MODE=0
export FM_STUDIO_UX_DISPATCH_IMPLEMENT=1
export FM_STUDIO_UX_MAX_ITERATIONS_PER_PAGE="$MAX_PASSES"
export FM_STUDIO_UX_CAMPAIGN_ID="$CAMPAIGN_ID"
export FM_STUDIO_UX_PICKUP_MODE="${FM_STUDIO_UX_PICKUP_MODE:-fresh}"
export CHATGPT_TIMEOUT_SEC="${CHATGPT_TIMEOUT_SEC:-600}"
export FM_STUDIO_BASE_URL="${FM_STUDIO_BASE_URL:-http://127.0.0.1:9792}"
export FM_STUDIO_UX_CHATGPT_PROJECT="${FM_STUDIO_UX_CHATGPT_PROJECT-Forge Market}"
export FM_STUDIO_UX_MODE="${FM_STUDIO_UX_MODE:-auto}"
export NOTIFY_PYTHON="${NOTIFY_PYTHON:-$HOME/Code/forge-cursor-bridge/.venv/bin/python3}"
export ASSESS_PYTHON="${ASSESS_PYTHON:-$REPO_ROOT/.venv/bin/python}"
export CDP_URL="${CDP_URL:-http://127.0.0.1:9222}"
export FORGE_STUDIO_UX_CURSOR_MODEL="${FORGE_STUDIO_UX_CURSOR_MODEL:-composer-2.5}"

LOOP_ARGS=("$REPO_ROOT" "$MANIFEST_REL" --campaign-id "$CAMPAIGN_ID" --max-iterations-per-page "$MAX_PASSES")
for slug in "${PAGE_SLUGS[@]}"; do
  LOOP_ARGS+=(--page-slug "$slug")
done
[[ "$DRY_RUN" -eq 1 ]] && LOOP_ARGS+=(--dry-run)

echo "[remediation] consumer=$CONSUMER_ID campaign=$CAMPAIGN_ID max_passes=$MAX_PASSES pages=${PAGE_SLUGS[*]:-all}"
echo "[remediation] matrix_room=$FM_STUDIO_UX_MATRIX_ROOM_ID studio=$FM_STUDIO_BASE_URL"

if [[ "$DRY_RUN" -ne 1 ]]; then
  if ! curl -fsS "${FM_STUDIO_BASE_URL}/health" >/dev/null 2>&1; then
    echo "[remediation] starting Market Studio on :9792…" >&2
    bash "$REPO_ROOT/scripts/start-market-studio.sh" --server-only >>/tmp/market-studio-server.log 2>&1 &
    for _i in $(seq 1 45); do
      curl -fsS "${FM_STUDIO_BASE_URL}/health" >/dev/null 2>&1 && break
      sleep 1
    done
    curl -fsS "${FM_STUDIO_BASE_URL}/health" >/dev/null 2>&1 || {
      echo "[remediation] Market Studio not healthy on ${FM_STUDIO_BASE_URL}" >&2
      exit 1
    }
  fi
  "$NOTIFY_PYTHON" "$TOOL_DIR/lib/matrix_audit.py" --expect-room "$FM_STUDIO_UX_MATRIX_ROOM_ID" --ping "remediation campaign $CAMPAIGN_ID starting" || {
    echo "[remediation] Matrix audit failed — check MATRIX_ACCESS_TOKEN / room membership" >&2
    exit 1
  }
fi

exec bash "$TOOL_DIR/run-studio-ux-pdca-loop.sh" "${LOOP_ARGS[@]}"
