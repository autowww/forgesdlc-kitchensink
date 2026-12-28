#!/usr/bin/env bash
# Resume implement phase for an existing split Studio UX campaign (phase 2 + finalize).
#
# Usage:
#   ./run-studio-ux-implement-campaign.sh <consumer_repo> <manifest_path> --campaign-id ID [options]
#
# Options:
#   --rank N          Implement only rank N per page (default: all ranks)
#   --all-ranks       Implement every posted job rank (default)
#   --paper           Paper Matrix + skip live Cursor where possible
#
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${1:-}"
MANIFEST_REL="${2:-}"
shift 2 || true

CAMPAIGN_ID=""
PAPER=0
JOB_RANK=1
ALL_RANKS=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    --campaign-id) CAMPAIGN_ID="${2:-}"; shift ;;
    --rank) JOB_RANK="${2:-1}"; ALL_RANKS=0; shift ;;
    --all-ranks) ALL_RANKS=1 ;;
    --paper) PAPER=1 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done

[[ -n "$REPO_ROOT" && -n "$MANIFEST_REL" && -n "$CAMPAIGN_ID" ]] || {
  echo "usage: $0 <consumer_repo> <manifest_path> --campaign-id ID [--rank N|--all-ranks] [--paper]" >&2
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

CONSUMER_ID="$(python3 -c "import yaml; print((yaml.safe_load(open('$MANIFEST_PATH')) or {}).get('consumer_id','forge-market'))")"
CODE_HUB="${CODE_HUB:-$HOME/Code}"
WORKBENCH_ROOT="${FORGE_STUDIO_UX_WORKBENCH_ROOT:-$CODE_HUB/workbench/studio-ux-pdca}"
CAMPAIGN_DIR="$WORKBENCH_ROOT/$CONSUMER_ID/$CAMPAIGN_ID"
[[ -d "$CAMPAIGN_DIR" ]] || { echo "campaign dir not found: $CAMPAIGN_DIR" >&2; exit 1; }

NOTIFY_PY="${NOTIFY_PYTHON:-$HOME/Code/forge-cursor-bridge/.venv/bin/python3}"
[[ -x "$NOTIFY_PY" ]] || NOTIFY_PY="python3"
PAGE_TOTAL="$(python3 -c "import yaml; m=yaml.safe_load(open('$MANIFEST_PATH')); print(len(m.get('pages') or []))")"

export FM_STUDIO_UX_SPLIT_MODE=1
export FM_STUDIO_UX_PLATINUM_SCORE="${FM_STUDIO_UX_PLATINUM_SCORE:-1}"
export FM_STUDIO_BASE_URL="${FM_STUDIO_BASE_URL:-http://127.0.0.1:9792}"

if [[ "$ALL_RANKS" -eq 1 ]]; then
  RANK_ARG="None"
else
  RANK_ARG="$JOB_RANK"
fi

IMPLEMENT_JOBS_FILE="$(mktemp)"
"$NOTIFY_PY" -c "
import json
from pathlib import Path
import sys
sys.path.insert(0, '$TOOL_DIR/lib')
from split_campaign import collect_implement_jobs
rank = $RANK_ARG
jobs = collect_implement_jobs(Path('$CAMPAIGN_DIR'), rank=rank)
pending = []
for job_path in jobs:
    rank_n = 0
    try:
        rank_n = int(json.loads(job_path.read_text())['rank'])
    except Exception:
        pass
    result = job_path.parent / (f'implement-result-r{rank_n:02d}.json' if rank_n else 'implement-result.json')
    if not result.is_file():
        pending.append(str(job_path))
Path('$IMPLEMENT_JOBS_FILE').write_text(json.dumps(pending), encoding='utf-8')
"
JOB_COUNT="$(python3 -c "import json; print(len(json.load(open('$IMPLEMENT_JOBS_FILE'))))")"
echo "[implement-campaign] consumer=$CONSUMER_ID campaign=$CAMPAIGN_ID pending_jobs=$JOB_COUNT"

if [[ "$JOB_COUNT" -eq 0 ]]; then
  echo "[implement-campaign] no pending implement jobs — finalizing only"
  rm -f "$IMPLEMENT_JOBS_FILE"
  FINALIZE_ARGS=(--campaign-dir "$CAMPAIGN_DIR" --consumer-id "$CONSUMER_ID" --campaign-id "$CAMPAIGN_ID" --page-total "$PAGE_TOTAL")
  [[ "$PAPER" -eq 1 ]] && FINALIZE_ARGS+=(--paper)
  "$NOTIFY_PY" "$TOOL_DIR/lib/split_campaign_finalize.py" "${FINALIZE_ARGS[@]}"
  exit 0
fi

IMPLEMENT_ARGS=(--no-paper)
[[ "$PAPER" -eq 1 ]] && IMPLEMENT_ARGS=(--paper)

"$NOTIFY_PY" -c "
import json
from pathlib import Path
import sys
sys.path.insert(0, '$TOOL_DIR/lib')
from matrix_live import matrix_live_configured
from matrix_send_body import notify_implement_event
body = '**[$CONSUMER_ID] IMPLEMENT PHASE START**\\nCampaign: \`$CAMPAIGN_ID\` · jobs queued: $JOB_COUNT'
paper = bool($PAPER) or not matrix_live_configured()
notify_implement_event(Path('$CAMPAIGN_DIR'), event='implement-phase-start', body=body, paper=paper)
"

idx=0
mapfile -t JOB_LIST < <(python3 -c "import json; print('\n'.join(json.load(open('$IMPLEMENT_JOBS_FILE'))))")
for job_path in "${JOB_LIST[@]}"; do
  [[ -n "$job_path" && -f "$job_path" ]] || continue
  idx=$((idx + 1))
  slug="$(python3 -c "import json; print(json.load(open('$job_path'))['page_slug'])")"
  echo "[implement-campaign] implement [$idx/$JOB_COUNT] $slug — $job_path"
  "$NOTIFY_PY" "$TOOL_DIR/lib/run_implement_phase.py" --job-path "$job_path" "${IMPLEMENT_ARGS[@]}" || true
done
rm -f "$IMPLEMENT_JOBS_FILE"

FINALIZE_ARGS=(--campaign-dir "$CAMPAIGN_DIR" --consumer-id "$CONSUMER_ID" --campaign-id "$CAMPAIGN_ID" --page-total "$PAGE_TOTAL")
[[ "$PAPER" -eq 1 ]] && FINALIZE_ARGS+=(--paper)
"$NOTIFY_PY" "$TOOL_DIR/lib/split_campaign_finalize.py" "${FINALIZE_ARGS[@]}"

echo "[implement-campaign] done campaign=$CAMPAIGN_DIR"
