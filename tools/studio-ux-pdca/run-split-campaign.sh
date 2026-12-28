#!/usr/bin/env bash
# Full-app split Studio UX campaign: analysis (all pages) → implement (rank 1 per page) → Element summary.
#
# Usage:
#   ./run-split-campaign.sh <consumer_repo> <manifest_path> [options]
#
# Options:
#   --campaign-id ID       Campaign id (default: fm-ux-split-YYYYMMDDTHHMMSSZ)
#   --max-pages N          Limit pages (0 = all manifest pages)
#   --rank N               Implement job rank per page (default: 1)
#   --all-ranks            Implement every posted job rank per page
#   --mock-gpt             Mock ChatGPT assessment
#   --dry-run              Print plan only
#   --paper                Paper Matrix + skip live Cursor gates where possible
#
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${1:-}"
MANIFEST_REL="${2:-}"
shift 2 || true

CAMPAIGN_ID="${FM_STUDIO_UX_CAMPAIGN_ID:-}"
MAX_PAGES="${FM_STUDIO_UX_MAX_PAGES:-0}"
MOCK_GPT=0
DRY_RUN=0
PAPER=0
JOB_RANK=1
ALL_RANKS=1
PAGE_SLUG_FILTER=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --campaign-id) CAMPAIGN_ID="${2:-}"; shift ;;
    --max-pages) MAX_PAGES="${2:-0}"; shift ;;
    --rank) JOB_RANK="${2:-1}"; ALL_RANKS=0; shift ;;
    --rank-only) JOB_RANK="${2:-1}"; ALL_RANKS=0; shift ;;
    --all-ranks) ALL_RANKS=1 ;;
    --mock-gpt) MOCK_GPT=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --paper) PAPER=1 ;;
    --page-slug) PAGE_SLUG_FILTER+=("${2:-}"); shift ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done

[[ -n "$REPO_ROOT" && -n "$MANIFEST_REL" ]] || {
  echo "usage: $0 <consumer_repo> <manifest_path> [--campaign-id ID] [--max-pages N] [--rank N] [--all-ranks] [--mock-gpt] [--dry-run] [--paper]" >&2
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
[[ -n "$CAMPAIGN_ID" ]] || CAMPAIGN_ID="fm-ux-split-$(date -u +%Y%m%dT%H%M%SZ)"
FORGE_RUN_ID="${FORGE_RUN_ID:-frun_$CAMPAIGN_ID}"
CODE_HUB="${CODE_HUB:-$HOME/Code}"
WORKBENCH_ROOT="${FORGE_STUDIO_UX_WORKBENCH_ROOT:-$CODE_HUB/workbench/studio-ux-pdca}"
CAMPAIGN_DIR="$WORKBENCH_ROOT/$CONSUMER_ID/$CAMPAIGN_ID"

NOTIFY_PY="${NOTIFY_PYTHON:-$HOME/Code/forge-cursor-bridge/.venv/bin/python3}"
[[ -x "$NOTIFY_PY" ]] || NOTIFY_PY="python3"
ASSESS_PY="${ASSESS_PYTHON:-}"
if [[ -z "$ASSESS_PY" && -x "$REPO_ROOT/.venv/bin/python" ]]; then
  ASSESS_PY="$REPO_ROOT/.venv/bin/python"
fi
[[ -n "$ASSESS_PY" ]] || ASSESS_PY="python3"

PAGE_TOTAL="$(python3 -c "import yaml; m=yaml.safe_load(open('$MANIFEST_PATH')); print(len(m.get('pages') or []))")"
FILTERED_PAGE_TOTAL="$PAGE_TOTAL"

echo "[split-campaign] consumer=$CONSUMER_ID campaign=$CAMPAIGN_ID pages=$PAGE_TOTAL all_ranks=$ALL_RANKS paper=$PAPER dry_run=$DRY_RUN"
echo "[split-campaign] workbench=$CAMPAIGN_DIR"

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[split-campaign] phase 1: run-studio-ux-analysis.sh --split-mode --campaign-id $CAMPAIGN_ID"
  echo "[split-campaign] phase 2: run_implement_phase.py for each implement-job under $CAMPAIGN_DIR/pages"
  echo "[split-campaign] phase 3: split_campaign_finalize.py"
  exit 0
fi

ANALYSIS_ARGS=(
  "$REPO_ROOT" "$MANIFEST_REL"
  --campaign-id "$CAMPAIGN_ID"
  --split-mode
)
[[ "$MAX_PAGES" -gt 0 ]] && ANALYSIS_ARGS+=(--max-pages "$MAX_PAGES")
[[ "$MOCK_GPT" -eq 1 ]] && ANALYSIS_ARGS+=(--mock-gpt)
for slug in "${PAGE_SLUG_FILTER[@]}"; do
  ANALYSIS_ARGS+=(--page-slug "$slug")
done

export FM_STUDIO_UX_PHASE=analysis
export FM_STUDIO_UX_SPLIT_MODE=1
export FM_STUDIO_UX_DISPATCH_IMPLEMENT=0
export FM_STUDIO_UX_PICKUP_MODE=fresh
export FM_STUDIO_UX_CAMPAIGN_ID="$CAMPAIGN_ID"
export FORGE_RUN_ID="$FORGE_RUN_ID"
export NOTIFY_PYTHON="$NOTIFY_PY"
export ASSESS_PYTHON="$ASSESS_PY"
export FM_STUDIO_UX_CHATGPT_PROJECT="${FM_STUDIO_UX_CHATGPT_PROJECT-Forge Market}"
export FM_STUDIO_UX_MODE="${FM_STUDIO_UX_MODE:-auto}"
export CDP_URL="${CDP_URL:-http://127.0.0.1:9222}"
export FM_STUDIO_BASE_URL="${FM_STUDIO_BASE_URL:-http://127.0.0.1:9792}"

echo "[split-campaign] === phase 1: analysis (all pages) ==="
bash "$TOOL_DIR/run-studio-ux-analysis.sh" "${ANALYSIS_ARGS[@]}"

FILTERED_PAGE_TOTAL="$(python3 -c "
import json
from pathlib import Path
summary = Path('$CAMPAIGN_DIR/campaign-summary.json')
if summary.is_file():
    data = json.loads(summary.read_text())
    queued = data.get('pages_queued') or []
    if queued:
        print(len(queued))
        raise SystemExit(0)
    analyzed = data.get('pages_analyzed') or []
    if analyzed:
        print(len(analyzed))
        raise SystemExit(0)
pages = Path('$CAMPAIGN_DIR/pages')
if pages.is_dir():
    print(len([p for p in pages.iterdir() if p.is_dir()]))
else:
    print($PAGE_TOTAL)
")"
PAGE_TOTAL="$FILTERED_PAGE_TOTAL"
echo "[split-campaign] campaign page total (filtered)=$PAGE_TOTAL"

echo "[split-campaign] === phase 2: implement ==="
if ! curl -fsS "${FM_STUDIO_BASE_URL:-http://127.0.0.1:9792}/health" >/dev/null 2>&1; then
  echo "[split-campaign] Studio down — starting server-only before implement…" >&2
  REPO_START="$REPO_ROOT/scripts/start-market-studio.sh"
  if [[ -f "$REPO_START" ]]; then
    bash "$REPO_START" --server-only >/dev/null 2>&1 || true
    for _i in $(seq 1 45); do
      curl -fsS "${FM_STUDIO_BASE_URL:-http://127.0.0.1:9792}/health" >/dev/null 2>&1 && break
      sleep 1
    done
  fi
fi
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
Path('$IMPLEMENT_JOBS_FILE').write_text(json.dumps([str(p) for p in jobs]), encoding='utf-8')
"
JOB_COUNT="$(python3 -c "import json; print(len(json.load(open('$IMPLEMENT_JOBS_FILE'))))")"
echo "[split-campaign] implement jobs queued: $JOB_COUNT"

IMPLEMENT_ARGS=(--no-paper)
[[ "$PAPER" -eq 1 ]] && IMPLEMENT_ARGS=(--paper)
unset SKIP_CURSOR_AGENT

"$NOTIFY_PY" -c "
import json
from pathlib import Path
import sys
sys.path.insert(0, '$TOOL_DIR/lib')
from matrix_live import matrix_live_configured
from matrix_messages import WORKCELL_ORCHESTRATOR, message_head
from matrix_send_body import notify_implement_event
body = message_head('$CONSUMER_ID', 'IMPLEMENT PHASE START', workcell=WORKCELL_ORCHESTRATOR) + '\\nCampaign: \`$CAMPAIGN_ID\` · jobs queued: $JOB_COUNT'
paper = bool($PAPER) or not matrix_live_configured()
notify_implement_event(Path('$CAMPAIGN_DIR'), event='implement-phase-start', body=body, paper=paper)
"

"$NOTIFY_PY" -c "
import json
from pathlib import Path
import sys
sys.path.insert(0, '$TOOL_DIR/lib')
from matrix_live import matrix_live_configured
from matrix_messages import build_campaign_message
from matrix_send_body import notify_implement_event
summary_path = Path('$CAMPAIGN_DIR/campaign-summary.json')
pages_done = 0
if summary_path.is_file():
    pages_done = len(json.loads(summary_path.read_text()).get('pages_analyzed', []))
body = build_campaign_message(
    consumer_id='$CONSUMER_ID',
    campaign_id='$CAMPAIGN_ID',
    event='campaign-analysis-complete',
    page_total=$PAGE_TOTAL,
    pages_done=pages_done,
    status='analysis complete — starting implementation phase',
    campaign_dir=Path('$CAMPAIGN_DIR'),
)
paper = bool($PAPER) or not matrix_live_configured()
notify_implement_event(Path('$CAMPAIGN_DIR'), event='campaign-analysis-complete', body=body, paper=paper)
"

mapfile -t JOB_LIST < <(python3 -c "import json; print('\n'.join(json.load(open('$IMPLEMENT_JOBS_FILE'))))")
idx=0
for job_path in "${JOB_LIST[@]}"; do
  [[ -n "$job_path" && -f "$job_path" ]] || continue
  idx=$((idx + 1))
  slug="$(python3 -c "import json; print(json.load(open('$job_path'))['page_slug'])")"
  echo "[split-campaign] implement [$idx/$JOB_COUNT] $slug — $job_path"
  "$NOTIFY_PY" "$TOOL_DIR/lib/run_implement_phase.py" --job-path "$job_path" "${IMPLEMENT_ARGS[@]}" || true
done
rm -f "$IMPLEMENT_JOBS_FILE"

echo "[split-campaign] === phase 3: finalize ==="
FINALIZE_ARGS=(
  --campaign-dir "$CAMPAIGN_DIR"
  --consumer-id "$CONSUMER_ID"
  --campaign-id "$CAMPAIGN_ID"
  --page-total "$PAGE_TOTAL"
)
[[ "$PAPER" -eq 1 ]] && FINALIZE_ARGS+=(--paper)
"$NOTIFY_PY" "$TOOL_DIR/lib/split_campaign_finalize.py" "${FINALIZE_ARGS[@]}"

echo "[split-campaign] done campaign=$CAMPAIGN_DIR"
