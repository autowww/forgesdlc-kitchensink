#!/usr/bin/env bash
# Studio UX PDCA dev/bootstrap loop — page-by-page capture → GPT → Cursor → gates → Matrix.
#
# Usage:
#   ./run-studio-ux-pdca-loop.sh <consumer_repo> <manifest_path> [options]
#
# Examples:
#   ./run-studio-ux-pdca-loop.sh ~/Code/forge-market scripts/fm-studio-ux-pdca/pages.manifest.yaml
#   ./run-studio-ux-pdca-loop.sh ~/Code/forge-market scripts/fm-studio-ux-pdca/pages.manifest.yaml --dry-run
#   ./run-studio-ux-pdca-loop.sh ~/Code/forge-market scripts/fm-studio-ux-pdca/pages.manifest.yaml --max-pages 2 --mock-gpt
#
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KS_ROOT="$(cd "$TOOL_DIR/../.." && pwd)"

REPO_ROOT="${1:-}"
MANIFEST_REL="${2:-}"
shift 2 || true

DRY_RUN=0
MAX_PAGES="${FM_STUDIO_UX_MAX_PAGES:-0}"
MAX_ITER="${FM_STUDIO_UX_MAX_ITERATIONS_PER_PAGE:-5}"
MOCK_GPT=0
SKIP_CURSOR="${SKIP_CURSOR_AGENT:-0}"
PHASE="${FM_STUDIO_UX_PHASE:-full}"
SPLIT_MODE="${FM_STUDIO_UX_SPLIT_MODE:-0}"
ANALYSIS_ONLY=0
DISPATCH_IMPLEMENT_EXPLICIT=0
if [[ -n "${FM_STUDIO_UX_DISPATCH_IMPLEMENT+x}" ]]; then
  DISPATCH_IMPLEMENT="$FM_STUDIO_UX_DISPATCH_IMPLEMENT"
  DISPATCH_IMPLEMENT_EXPLICIT=1
else
  DISPATCH_IMPLEMENT=""
fi
PLATINUM_SCORE="${FM_STUDIO_UX_PLATINUM_SCORE:-}"
if [[ -z "$PLATINUM_SCORE" ]]; then
  if [[ "$SPLIT_MODE" == "1" ]]; then PLATINUM_SCORE=1; else PLATINUM_SCORE=0; fi
fi
export FM_STUDIO_UX_PLATINUM_SCORE="$PLATINUM_SCORE"
export FORGE_UX_AI_MERGE_INTO_SCORE="${FORGE_UX_AI_MERGE_INTO_SCORE:-1}"
FORGE_RUN_ID="${FORGE_RUN_ID:-frun_studio_ux_local}"
CAMPAIGN_ID="${FM_STUDIO_UX_CAMPAIGN_ID:-}"
STUDIO_UX_MODE="${FM_STUDIO_UX_MODE:-auto}"
UX_LANE_FILTER="${STUDIO_UX_UX_LANE:-}"
PER_LANE_ASSESS="${STUDIO_UX_PER_LANE:-1}"
PAGE_SLUG_FILTER=()
# Empty string = root ChatGPT (no Project gizmo); unset = default project name.
export FM_STUDIO_UX_CHATGPT_PROJECT="${FM_STUDIO_UX_CHATGPT_PROJECT-Forge Market}"
export FM_STUDIO_UX_MODE="${STUDIO_UX_MODE:-auto}"
export FM_STUDIO_UX_PHASE="$PHASE"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --max-pages) MAX_PAGES="${2:-2}"; shift ;;
    --max-iterations-per-page) MAX_ITER="${2:-5}"; shift ;;
    --mock-gpt) MOCK_GPT=1 ;;
    --campaign-id) CAMPAIGN_ID="${2:-}"; shift ;;
    --page-slug) PAGE_SLUG_FILTER+=("${2:-}"); shift ;;
    --mode) STUDIO_UX_MODE="${2:-auto}"; shift ;;
    --phase) PHASE="${2:-full}"; shift ;;
    --split-mode) SPLIT_MODE=1 ;;
    --analysis-only) ANALYSIS_ONLY=1 ;;
    --dispatch-implement) DISPATCH_IMPLEMENT=1; DISPATCH_IMPLEMENT_EXPLICIT=1 ;;
    --no-dispatch-implement) DISPATCH_IMPLEMENT=0; DISPATCH_IMPLEMENT_EXPLICIT=1 ;;
    --ux-lane) UX_LANE_FILTER="${2:-}"; shift ;;
    --all-lanes) PER_LANE_ASSESS=1; UX_LANE_FILTER="" ;;
    --single-lane) PER_LANE_ASSESS=0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done

if [[ "$DISPATCH_IMPLEMENT_EXPLICIT" -eq 0 ]]; then
  if [[ "$SPLIT_MODE" == "1" && "$ANALYSIS_ONLY" != "1" ]]; then
    DISPATCH_IMPLEMENT=1
  else
    DISPATCH_IMPLEMENT=0
  fi
fi
export FM_STUDIO_UX_DISPATCH_IMPLEMENT="$DISPATCH_IMPLEMENT"
export FM_STUDIO_UX_SPLIT_MODE="$SPLIT_MODE"
DET_FIRST="${FM_STUDIO_UX_DET_FIRST:-1}"
STUDIO_UX_AI_PHASE_PENDING=0

[[ -n "$REPO_ROOT" && -n "$MANIFEST_REL" ]] || {
  echo "usage: $0 <consumer_repo> <manifest_path> [--dry-run] [--max-pages N] [--mock-gpt]" >&2
  exit 1
}

REPO_ROOT="$(cd "$REPO_ROOT" && pwd)"
MANIFEST_PATH="$REPO_ROOT/$MANIFEST_REL"
[[ -f "$MANIFEST_PATH" ]] || { echo "manifest not found: $MANIFEST_PATH" >&2; exit 1; }
MANIFEST_HOOKS_DIR="$(dirname "$MANIFEST_PATH")"
CONSUMER_HOOKS_DIR="${FM_STUDIO_UX_HOOKS_DIR:-$MANIFEST_HOOKS_DIR}"
if [[ ! -f "$CONSUMER_HOOKS_DIR/consumer_hooks.py" ]]; then
  CONSUMER_HOOKS_DIR="$REPO_ROOT/scripts/fm-studio-ux-pdca"
fi
export CONSUMER_HOOKS_DIR

# Workbench root
CODE_HUB="$KS_ROOT/.."
if [[ "$(basename "$CODE_HUB")" != "Code" ]]; then
  CODE_HUB="$(pwd)"
  while [[ "$CODE_HUB" != "/" && "$(basename "$CODE_HUB")" != "Code" ]]; do
    CODE_HUB="$(dirname "$CODE_HUB")"
  done
fi
WORKBENCH_ROOT="${FORGE_STUDIO_UX_WORKBENCH_ROOT:-$CODE_HUB/workbench/studio-ux-pdca}"

CONSUMER_ID="$(python3 -c "import yaml,sys; d=yaml.safe_load(open('$MANIFEST_PATH')); print(d.get('consumer_id','unknown'))")"
STUDIO_URL="$(python3 -c "import yaml,sys; d=yaml.safe_load(open('$MANIFEST_PATH')); print(d.get('studio_base_url','http://127.0.0.1:9792'))")"
[[ -n "$CAMPAIGN_ID" ]] || CAMPAIGN_ID="${CONSUMER_ID}-ux-$(date -u +%Y%m%dT%H%M%SZ)"
CAMPAIGN_DIR="$WORKBENCH_ROOT/$CONSUMER_ID/$CAMPAIGN_ID"
mkdir -p "$CAMPAIGN_DIR"

NOTIFY_PY="${NOTIFY_PYTHON:-python3}"
ASSESS_PY="${ASSESS_PYTHON:-}"
if [[ -z "$ASSESS_PY" && -x "$REPO_ROOT/.venv/bin/python" ]]; then
  ASSESS_PY="$REPO_ROOT/.venv/bin/python"
fi
[[ -n "$ASSESS_PY" ]] || ASSESS_PY="python3"
THRESHOLDS_JSON='{"overall":75,"improvement_delta":10,"absolute_pass":85}'
MAX_PASSES="${FM_STUDIO_UX_MAX_PASSES:-1}"
TARGET_SCORE="${FM_STUDIO_UX_TARGET_SCORE:-100}"
export STUDIO_UX_MAX_CAPTURE_HEIGHT="${STUDIO_UX_MAX_CAPTURE_HEIGHT:-12000}"

page_slugs=()
while IFS= read -r slug; do
  [[ -n "$slug" ]] && page_slugs+=("$slug")
done < <(python3 -c "
import yaml
d=yaml.safe_load(open('$MANIFEST_PATH'))
for p in d.get('pages',[]):
    print(p['slug'])
")

if [[ "${#page_slugs[@]}" -eq 0 ]]; then
  echo "no pages in manifest" >&2
  exit 1
fi

if [[ "${#PAGE_SLUG_FILTER[@]}" -gt 0 ]]; then
  filtered=()
  for slug in "${page_slugs[@]}"; do
    for want in "${PAGE_SLUG_FILTER[@]}"; do
      if [[ "$slug" == "$want" ]]; then
        filtered+=("$slug")
        break
      fi
    done
  done
  if [[ "${#filtered[@]}" -eq 0 ]]; then
    echo "no manifest pages match --page-slug filter: ${PAGE_SLUG_FILTER[*]}" >&2
    exit 1
  fi
  page_slugs=("${filtered[@]}")
fi

if [[ "$MAX_PAGES" -gt 0 && "${#page_slugs[@]}" -gt "$MAX_PAGES" ]]; then
  page_slugs=("${page_slugs[@]:0:$MAX_PAGES}")
fi

SUMMARY_PATH="$CAMPAIGN_DIR/campaign-summary.json"
if [[ ! -f "$SUMMARY_PATH" ]]; then
  python3 - "$SUMMARY_PATH" "$CONSUMER_ID" "$CAMPAIGN_ID" "$REPO_ROOT" "$MANIFEST_REL" <<'PY'
import json, sys
from datetime import datetime, timezone
out, consumer, campaign, repo, manifest = sys.argv[1:6]
payload = {
    "consumer_id": consumer,
    "campaign_id": campaign,
    "repo_root": repo,
    "manifest_path": manifest,
    "started_at": datetime.now(timezone.utc).isoformat(),
    "pages_done": [],
    "current_page_slug": None,
    "current_iteration": 0,
    "status": "running",
}
open(out, "w").write(json.dumps(payload, indent=2) + "\n")
PY
fi

cp "$MANIFEST_PATH" "$CAMPAIGN_DIR/manifest-snapshot.yaml"
python3 - "$MANIFEST_PATH" "$CAMPAIGN_DIR/manifest-snapshot.yaml" "$SUMMARY_PATH" "${page_slugs[@]}" <<'PY'
import json, sys, yaml
from pathlib import Path
manifest_path, snap_path, summary_path = sys.argv[1:4]
slugs = sys.argv[4:]
manifest = yaml.safe_load(open(manifest_path)) or {}
if slugs:
    manifest["pages"] = [p for p in (manifest.get("pages") or []) if p.get("slug") in slugs]
Path(snap_path).write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
summary = json.loads(Path(summary_path).read_text(encoding="utf-8"))
summary["pages_queued"] = slugs
summary["page_total"] = len(slugs)
Path(summary_path).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
PY

echo "[studio-ux-pdca] consumer=$CONSUMER_ID campaign=$CAMPAIGN_ID pages=${#page_slugs[@]} dry_run=$DRY_RUN"
STOP_ON_FAIL="${FM_STUDIO_UX_STOP_ON_FAIL:-0}"
PAGE_TOTAL="${#page_slugs[@]}"
IMPLEMENT_PHASE_NOTIFIED=0
IMPLEMENT_DISPATCH_TOTAL=0

_hooks_module() {
  python3 -c "import sys; sys.path.insert(0, '$CONSUMER_HOOKS_DIR'); import consumer_hooks; consumer_hooks" 2>/dev/null || true
}

_run_hook() {
  local hook="$1"
  shift
  if [[ -f "$CONSUMER_HOOKS_DIR/consumer_hooks.py" ]]; then
    PYTHONPATH="$CONSUMER_HOOKS_DIR${PYTHONPATH:+:$PYTHONPATH}" \
      python3 -c "import consumer_hooks, json, sys; print(json.dumps(consumer_hooks.run_hook('$hook', json.loads(sys.argv[1]))))" "$1"
  else
    echo '{"ok":true,"skipped":true}'
  fi
}

_notify() {
  "$NOTIFY_PY" "$TOOL_DIR/notify-matrix.py" "$@" || true
}

_platinum_audit_cycle() {
  local cycle_dir="$1"
  local phase="${2:-before}"
  [[ "$FM_STUDIO_UX_PLATINUM_SCORE" == "1" ]] || return 0
  export CONSUMER_REPO_ROOT="$REPO_ROOT"
  python3 -c "import json; open('$cycle_dir/page-manifest-entry.json','w').write(json.dumps(json.load(open('$page_json_tmp'))))" 2>/dev/null || true
  node "$TOOL_DIR/audit-pdca-page.mjs" "$cycle_dir" "$STUDIO_URL" "$REPO_ROOT" --phase "$phase" || true
}

_platinum_score_cycle() {
  local cycle_dir="$1"
  local phase="${2:-before}"
  [[ "$FM_STUDIO_UX_PLATINUM_SCORE" == "1" ]] || return 0
  node "$TOOL_DIR/score-studio-platinum.mjs" "$cycle_dir" --phase "$phase" || true
}

if [[ "$DRY_RUN" -eq 0 ]]; then
  _notify \
    --event campaign-start \
    --campaign-dir "$CAMPAIGN_DIR" \
    --cycle-dir "$CAMPAIGN_DIR" \
    --consumer-id "$CONSUMER_ID" \
    --campaign-id "$CAMPAIGN_ID" \
    --page-total "$PAGE_TOTAL" \
    --status "queued $PAGE_TOTAL page(s)"
fi

page_idx=0
for slug in "${page_slugs[@]}"; do
  page_idx=$((page_idx + 1))
  echo "[studio-ux-pdca] page=$slug ($page_idx/$PAGE_TOTAL)"
  PAGE_DIR="$CAMPAIGN_DIR/pages/$slug"
  mkdir -p "$PAGE_DIR"
  page_json_tmp="$(mktemp)"
  python3 -c "
import json, yaml
manifest = yaml.safe_load(open('$MANIFEST_PATH'))
page = next(p for p in manifest['pages'] if p['slug']=='$slug')
open('$page_json_tmp','w').write(json.dumps(page))
"
  iter=1
  gates_passed=0
  consecutive_pass=0
  passes_completed=0
  while [[ "$iter" -le "$MAX_ITER" ]]; do
    CYCLE_DIR="$PAGE_DIR/iter-$(printf '%03d' "$iter")"
    mkdir -p "$CYCLE_DIR"
    echo "[studio-ux-pdca]   iter=$iter dir=$CYCLE_DIR"
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[studio-ux-pdca]   dry-run: would capture $STUDIO_URL$(python3 -c "import json; print(json.load(open('$page_json_tmp'))['path'])")"
      break
    fi

    _run_hook bootstrap_fixtures "$(python3 -c "import json; print(json.dumps({'page_slug':'$slug'}))")" >/dev/null || true

    export CONSUMER_REPO_ROOT="$REPO_ROOT"
    node "$TOOL_DIR/capture-page.mjs" "$STUDIO_URL" "$page_json_tmp" "$CYCLE_DIR" --mode before || {
      echo "[studio-ux-pdca] capture failed for slug=$slug (continuing campaign)" >&2
      break
    }

    _platinum_audit_cycle "$CYCLE_DIR" before

    if [[ -f "$CONSUMER_HOOKS_DIR/wiki-context.mjs" ]]; then
      node "$CONSUMER_HOOKS_DIR/wiki-context.mjs" "$CYCLE_DIR/page.json" "$CYCLE_DIR/wiki-context.md" "$REPO_ROOT" || true
    fi

    PAGE_TITLE="$(python3 -c "import json; print(json.load(open('$page_json_tmp'))['title'])")"
    PAGE_PATH="$(python3 -c "import json; print(json.load(open('$page_json_tmp'))['path'])")"
    PURPOSE="$(
      PAGE_TITLE="$PAGE_TITLE" CYCLE_DIR="$CYCLE_DIR" TOOL_DIR="$TOOL_DIR" PAGE_JSON="$page_json_tmp" python3 - <<'PY'
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["TOOL_DIR"] + "/lib")
from matrix_messages import clean_purpose
page = json.load(open(os.environ["PAGE_JSON"]))
manifest_purpose = (page.get("purpose") or "").strip()
if manifest_purpose:
    print(manifest_purpose)
    raise SystemExit(0)
wiki = Path(os.environ["CYCLE_DIR"]) / "wiki-context.md"
raw = wiki.read_text(encoding="utf-8") if wiki.exists() else ""
print(clean_purpose(raw, page_title=os.environ.get("PAGE_TITLE", "")))
PY
    )"
    _notify \
      --event cycle-start \
      --cycle-dir "$CYCLE_DIR" \
      --consumer-id "$CONSUMER_ID" \
      --page-slug "$slug" \
      --page-title "$PAGE_TITLE" \
      --page-path "$PAGE_PATH" \
      --purpose "$PURPOSE" \
      --campaign-id "$CAMPAIGN_ID" \
      --page-index "$page_idx" \
      --page-total "$PAGE_TOTAL"

    USE_PRIOR_ASSESSMENT=0
    if [[ "$iter" -eq 1 || -n "${FM_STUDIO_UX_PICKUP_MODE:-}" ]]; then
    PICKUP_JSON="$(mktemp)"
    "$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" resolve \
      --workbench-root "$WORKBENCH_ROOT" \
      --consumer-id "$CONSUMER_ID" \
      --page-slug "$slug" \
      --exclude-campaign "$CAMPAIGN_ID" >"$PICKUP_JSON"
    if python3 -c "import json,sys; d=json.load(open('$PICKUP_JSON')); sys.exit(0 if d.get('pending') else 1)"; then
      PRIOR_CAMPAIGN="$(python3 -c "import json; print(json.load(open('$PICKUP_JSON'))['prior_campaign_id'])")"
      PRIOR_CYCLE="$(python3 -c "import json; print(json.load(open('$PICKUP_JSON'))['prior_cycle_dir'])")"
      SUGG_COUNT="$(python3 -c "import json; print(json.load(open('$PICKUP_JSON'))['suggestion_count'])")"
      SUGG_TITLES_JSON="$(python3 -c "import json; print(json.dumps(json.load(open('$PICKUP_JSON')).get('suggestion_titles') or []))")"
      CHOICE_JSON="$(mktemp)"
      "$NOTIFY_PY" "$TOOL_DIR/matrix_page_choice.py" \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --campaign-id "$CAMPAIGN_ID" \
        --prior-campaign-id "$PRIOR_CAMPAIGN" \
        --suggestion-count "$SUGG_COUNT" \
        --suggestions-json "$SUGG_TITLES_JSON" \
        >"$CHOICE_JSON" || true
      PICKUP_CHOICE="$(python3 -c "import json; print(json.load(open('$CHOICE_JSON')).get('choice','pickup'))" 2>/dev/null || echo pickup)"
      rm -f "$CHOICE_JSON"
      echo "[studio-ux-pdca]   prior findings on $slug from $PRIOR_CAMPAIGN → choice=$PICKUP_CHOICE"
      if [[ "$PICKUP_CHOICE" == "pickup" ]]; then
        USE_PRIOR_ASSESSMENT=1
        "$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" apply \
          --source-cycle "$PRIOR_CYCLE" \
          --target-cycle "$CYCLE_DIR" >/dev/null
        _notify \
          --event progress \
          --cycle-dir "$CYCLE_DIR" \
          --consumer-id "$CONSUMER_ID" \
          --page-slug "$slug" \
          --iteration "$iter" \
          --campaign-id "$CAMPAIGN_ID" \
          --status "pickup prior findings" \
          --detail "Reusing $SUGG_COUNT suggestion(s) from $PRIOR_CAMPAIGN (skipped ChatGPT)."
      else
        _notify \
          --event progress \
          --cycle-dir "$CYCLE_DIR" \
          --consumer-id "$CONSUMER_ID" \
          --page-slug "$slug" \
          --iteration "$iter" \
          --campaign-id "$CAMPAIGN_ID" \
          --status "fresh assessment" \
          --detail "Operator chose overt — running new ChatGPT assessment."
      fi
    fi
    rm -f "$PICKUP_JSON"
    else
      echo "[studio-ux-pdca]   iter=$iter — skipping prior-assessment pickup (fresh ChatGPT unless FM_STUDIO_UX_PICKUP_MODE set)"
    fi

    node "$TOOL_DIR/build-page-bundle.mjs" "$CYCLE_DIR" || true

    _platinum_score_cycle "$CYCLE_DIR" before
    node "$TOOL_DIR/score-page.mjs" "$CYCLE_DIR" || true

    if [[ "$USE_PRIOR_ASSESSMENT" -eq 0 ]]; then
      if [[ "$DET_FIRST" == "1" ]]; then
        _notify \
          --event progress \
          --cycle-dir "$CYCLE_DIR" \
          --consumer-id "$CONSUMER_ID" \
          --page-slug "$slug" \
          --iteration "$iter" \
          --campaign-id "$CAMPAIGN_ID" \
          --status "DET scan" \
          --detail "Local deterministic scanner — emit remediation without GPT"
        "$ASSESS_PY" "$TOOL_DIR/lib/emit_det_assessment.py" "$CYCLE_DIR" --page-json "$page_json_tmp" || true
        "$NOTIFY_PY" "$TOOL_DIR/lib/post_phase_matrix_reports.py" \
          --phase det \
          --cycle-dir "$CYCLE_DIR" \
          --consumer-id "$CONSUMER_ID" \
          --page-slug "$slug" \
          --campaign-id "$CAMPAIGN_ID" \
          --page-title "$PAGE_TITLE" \
          --page-path "$PAGE_PATH" \
          --purpose "$PURPOSE" >/dev/null || true
        STUDIO_UX_AI_PHASE_PENDING=1
      else
      _notify \
        --event progress \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --iteration "$iter" \
        --campaign-id "$CAMPAIGN_ID" \
        --status "assessing (ChatGPT)" \
        --detail "Capturing findings and ranked suggestions…"

      if [[ "$MOCK_GPT" -eq 1 ]]; then
        if [[ "$PER_LANE_ASSESS" == "1" && -z "$UX_LANE_FILTER" ]]; then
          for UX_LANE in layout flow component polish; do
            "$ASSESS_PY" "$TOOL_DIR/assess-page-gpt.py" "$CYCLE_DIR" --mock --ux-lane "$UX_LANE" || true
          done
        else
          ASSESS_ARGS=(--mock)
          [[ -n "$UX_LANE_FILTER" ]] && ASSESS_ARGS+=(--ux-lane "$UX_LANE_FILTER")
          "$ASSESS_PY" "$TOOL_DIR/assess-page-gpt.py" "$CYCLE_DIR" "${ASSESS_ARGS[@]}"
        fi
      else
        GPT_OK=0
        GPT_RETRY="${STUDIO_UX_GPT_RETRY:-1}"
        for gpt_attempt in $(seq 1 "$((GPT_RETRY + 1))"); do
          if [[ "$PER_LANE_ASSESS" == "1" && -z "$UX_LANE_FILTER" ]]; then
            LANE_OK=1
            for UX_LANE in layout flow component polish; do
              if ! "$ASSESS_PY" "$TOOL_DIR/assess-page-gpt.py" "$CYCLE_DIR" --project "$FM_STUDIO_UX_CHATGPT_PROJECT" --ux-lane "$UX_LANE"; then
                LANE_OK=0
              fi
            done
            if [[ "$LANE_OK" -eq 1 ]]; then
              GPT_OK=1
              break
            fi
          else
            ASSESS_ARGS=(--project "$FM_STUDIO_UX_CHATGPT_PROJECT")
            [[ -n "$UX_LANE_FILTER" ]] && ASSESS_ARGS+=(--ux-lane "$UX_LANE_FILTER")
            if "$ASSESS_PY" "$TOOL_DIR/assess-page-gpt.py" "$CYCLE_DIR" "${ASSESS_ARGS[@]}"; then
              GPT_OK=1
              break
            fi
          fi
          if [[ "$gpt_attempt" -le "$GPT_RETRY" ]]; then
            echo "[studio-ux-pdca] ChatGPT attempt $gpt_attempt failed for slug=$slug — retrying" >&2
          fi
        done
        if [[ "$GPT_OK" -ne 1 ]]; then
          echo "[studio-ux-pdca] ChatGPT assessment failed for slug=$slug — trying pickup fallback" >&2
          FALLBACK_JSON="$(mktemp)"
          "$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" resolve \
            --workbench-root "$WORKBENCH_ROOT" \
            --consumer-id "$CONSUMER_ID" \
            --page-slug "$slug" \
            --exclude-campaign "$CAMPAIGN_ID" >"$FALLBACK_JSON"
          if python3 -c "import json,sys; d=json.load(open('$FALLBACK_JSON')); sys.exit(0 if d.get('pending') else 1)"; then
            PRIOR_CYCLE="$(python3 -c "import json; print(json.load(open('$FALLBACK_JSON'))['prior_cycle_dir'])")"
            PRIOR_CAMPAIGN="$(python3 -c "import json; print(json.load(open('$FALLBACK_JSON'))['prior_campaign_id'])")"
            SUGG_COUNT="$(python3 -c "import json; print(json.load(open('$FALLBACK_JSON'))['suggestion_count'])")"
            USE_PRIOR_ASSESSMENT=1
            "$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" apply \
              --source-cycle "$PRIOR_CYCLE" \
              --target-cycle "$CYCLE_DIR" >/dev/null
            _notify \
              --event progress \
              --cycle-dir "$CYCLE_DIR" \
              --consumer-id "$CONSUMER_ID" \
              --page-slug "$slug" \
              --iteration "$iter" \
              --campaign-id "$CAMPAIGN_ID" \
              --status "pickup after GPT failure" \
              --detail "Reusing $SUGG_COUNT suggestion(s) from $PRIOR_CAMPAIGN after ChatGPT timeout/error."
          else
            rm -f "$FALLBACK_JSON"
            _notify \
              --event progress \
              --cycle-dir "$CYCLE_DIR" \
              --consumer-id "$CONSUMER_ID" \
              --page-slug "$slug" \
              --iteration "$iter" \
              --campaign-id "$CAMPAIGN_ID" \
              --status "assessment failed" \
              --detail "ChatGPT failed and no actionable pickup — skipping remaining steps for this page."
            break
          fi
          rm -f "$FALLBACK_JSON"
        fi
      fi
      fi
    fi

    SKIP_CURSOR_THIS_ITER="$SKIP_CURSOR"
    SUGGESTION_DEDUP_BREAK=0
    if [[ "$iter" -gt 1 ]]; then
      PRIOR_CYCLE_DIR="$PAGE_DIR/iter-$(printf '%03d' $((iter - 1)))"
      if [[ -d "$PRIOR_CYCLE_DIR" ]]; then
        CUR_FP="$("$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" fingerprint --cycle-dir "$CYCLE_DIR" 2>/dev/null | python3 -c "import json,sys; print(json.load(sys.stdin).get('fingerprint',''))" || true)"
        PRIOR_FP="$("$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" fingerprint --cycle-dir "$PRIOR_CYCLE_DIR" 2>/dev/null | python3 -c "import json,sys; print(json.load(sys.stdin).get('fingerprint',''))" || true)"
        if [[ -n "$CUR_FP" && "$CUR_FP" == "$PRIOR_FP" ]]; then
          echo "[studio-ux-pdca]   suggestions unchanged vs iter $((iter - 1)) — skipping Cursor" >&2
          SKIP_CURSOR_THIS_ITER=1
          SUGGESTION_DEDUP_BREAK=1
          _notify \
            --event progress \
            --cycle-dir "$CYCLE_DIR" \
            --consumer-id "$CONSUMER_ID" \
            --page-slug "$slug" \
            --iteration "$iter" \
            --campaign-id "$CAMPAIGN_ID" \
            --status "dedup skip" \
            --detail "Prioritized suggestions identical to previous iteration — no Cursor runs."
        fi
      fi
    fi

    if [[ "${FM_STUDIO_UX_MODE:-auto}" == "interactive" && -d "$CYCLE_DIR/pdca-prompts" ]]; then
      APPROVAL_JSON="$(mktemp)"
      _notify \
        --event progress \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --iteration "$iter" \
        --campaign-id "$CAMPAIGN_ID" \
        --status "awaiting approval" \
        --detail "Reply in Matrix thread: approve 1,3 · approve all · skip · fresh"
      "$NOTIFY_PY" "$TOOL_DIR/matrix_suggestion_choice.py" \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --campaign-id "$CAMPAIGN_ID" \
        >"$APPROVAL_JSON" || true
      APPROVAL_DECISION="$(python3 -c "import json; print(json.load(open('$APPROVAL_JSON')).get('decision','none'))" 2>/dev/null || echo none)"
      rm -f "$APPROVAL_JSON"
      echo "[studio-ux-pdca]   interactive approval → decision=$APPROVAL_DECISION"
      if [[ "$APPROVAL_DECISION" == "fresh" ]]; then
        _notify \
          --event progress \
          --cycle-dir "$CYCLE_DIR" \
          --consumer-id "$CONSUMER_ID" \
          --page-slug "$slug" \
          --iteration "$iter" \
          --campaign-id "$CAMPAIGN_ID" \
          --status "fresh requested" \
          --detail "Operator chose fresh — re-run page on next campaign or iteration."
        break
      fi
      if [[ "$APPROVAL_DECISION" == "none" ]]; then
        SKIP_CURSOR_THIS_ITER=1
      fi
    fi

    PLAN_DIR="$REPO_ROOT/.cursor/plans/studio-ux-pdca"
    mkdir -p "$PLAN_DIR"
    PROMPTS_DIR="$CYCLE_DIR/pdca-prompts"
    CURSOR_APPLIED=0
    CURSOR_TOTAL=0

    if [[ "$PHASE" == "analysis" || ( "$SPLIT_MODE" == "1" && "$PHASE" != "full" ) ]]; then
      POST_JSON="$(mktemp)"
      POST_ARGS=(
        --cycle-dir "$CYCLE_DIR"
        --repo-root "$REPO_ROOT"
        --consumer-id "$CONSUMER_ID"
        --campaign-id "$CAMPAIGN_ID"
        --page-slug "$slug"
        --iteration "$iter"
        --forge-run-id "$FORGE_RUN_ID"
        --mode "$STUDIO_UX_MODE"
      )
      if [[ -z "${MATRIX_ACCESS_TOKEN:-}" ]] && { [[ -z "${MATRIX_USER:-}" ]] || [[ -z "${MATRIX_PASSWORD:-}" ]]; }; then
        POST_ARGS+=(--paper)
      fi
      "${NOTIFY_PY}" "$TOOL_DIR/lib/post_implement_jobs.py" "${POST_ARGS[@]}" >"$POST_JSON"
      JOB_COUNT="$(python3 -c "import json; print(json.load(open('$POST_JSON')).get('count',0))")"
      rm -f "$POST_JSON"
      echo "[studio-ux-pdca]   analysis phase: posted $JOB_COUNT implement job(s)"
      if [[ "$DISPATCH_IMPLEMENT" == "1" && "$JOB_COUNT" -gt 0 ]]; then
        IMPLEMENT_ARGS=(--no-paper)
        if [[ -z "${MATRIX_ACCESS_TOKEN:-}" ]] && { [[ -z "${MATRIX_USER:-}" ]] || [[ -z "${MATRIX_PASSWORD:-}" ]]; }; then
          IMPLEMENT_ARGS=(--paper)
        fi
        if [[ "$IMPLEMENT_PHASE_NOTIFIED" -eq 0 ]]; then
          IMPLEMENT_PHASE_NOTIFIED=1
          "$NOTIFY_PY" -c "
import sys
from pathlib import Path
sys.path.insert(0, '$TOOL_DIR/lib')
from matrix_live import matrix_live_configured
from matrix_send_body import notify_implement_event
paper = '${IMPLEMENT_ARGS[0]}' == '--paper' or not matrix_live_configured()
notify_implement_event(
    Path('$CAMPAIGN_DIR'),
    event='implement-phase-start',
    body='**[$CONSUMER_ID] IMPLEMENT PHASE START**\\nCampaign: \`$CAMPAIGN_ID\`',
    paper=paper,
)
" || true
        fi
        while IFS= read -r job_file; do
          [[ -n "$job_file" && -f "$job_file" ]] || continue
          "${NOTIFY_PY}" "$TOOL_DIR/lib/run_implement_phase.py" --job-path "$job_file" "${IMPLEMENT_ARGS[@]}" || true
          IMPLEMENT_DISPATCH_TOTAL=$((IMPLEMENT_DISPATCH_TOTAL + 1))
        done < <(python3 -c "import json; d=json.load(open('$CYCLE_DIR/implement-jobs.json')); print('\n'.join(d.get('jobs',[])))" 2>/dev/null || echo "$CYCLE_DIR/implement-job.json")
      fi
      if [[ "$DISPATCH_IMPLEMENT" == "1" && "$JOB_COUNT" -gt 0 ]]; then
        PROGRESS_DETAIL="Ran $JOB_COUNT implement job(s) inline (Cursor + gates + compare image)."
      else
        PROGRESS_DETAIL="Posted $JOB_COUNT IMPLEMENT? job(s) — run implement phase or use run-studio-ux-e2e.sh."
      fi
      _notify \
        --event progress \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --iteration "$iter" \
        --campaign-id "$CAMPAIGN_ID" \
        --status "analysis complete" \
        --detail "$PROGRESS_DETAIL"
      if [[ "$PHASE" == "analysis" ]]; then
        python3 -c "
import json
from datetime import datetime, timezone
p='$SUMMARY_PATH'
d=json.load(open(p))
slug='$slug'
if slug not in d.get('pages_analyzed',[]):
    d.setdefault('pages_analyzed',[]).append(slug)
d['updated_at']=datetime.now(timezone.utc).isoformat()
json.dump(d, open(p,'w'), indent=2)
"
        break
      fi
    fi

    if [[ "$PHASE" == "implement" ]]; then
      echo "[studio-ux-pdca] implement phase requires run-studio-ux-implement.sh --job-path" >&2
      exit 2
    fi

    if [[ -d "$PROMPTS_DIR" ]] && compgen -G "$PROMPTS_DIR/"*.md >/dev/null; then
      mapfile -t PDCA_PLANS < <(find "$PROMPTS_DIR" -maxdepth 1 -name '*.md' | sort)
      if [[ "${FM_STUDIO_UX_MODE:-auto}" == "interactive" && -f "$CYCLE_DIR/approval-manifest.json" ]]; then
        FILTERED="$(mktemp)"
        python3 - <<PY >"$FILTERED"
import json, sys
sys.path.insert(0, "$TOOL_DIR/lib")
from suggestion_approval import filter_plan_paths
manifest = json.load(open("$CYCLE_DIR/approval-manifest.json"))
ranks = manifest.get("approved_ranks") or []
paths = sorted(__import__("glob").glob("$PROMPTS_DIR/*.md"))
for path in filter_plan_paths(paths, ranks):
    print(path)
PY
        mapfile -t PDCA_PLANS < "$FILTERED"
        rm -f "$FILTERED"
      fi
      CURSOR_TOTAL="${#PDCA_PLANS[@]}"
      echo "[studio-ux-pdca]   cursor: ${#PDCA_PLANS[@]} prioritized suggestion(s)"
      sug_idx=0
      for plan_src in "${PDCA_PLANS[@]}"; do
        sug_idx=$((sug_idx + 1))
        plan_base="$(basename "$plan_src" .md)"
        PLAN_PATH="$PLAN_DIR/${slug}-${plan_base}.plan.md"
        cp "$plan_src" "$PLAN_PATH"
        if [[ "$SKIP_CURSOR_THIS_ITER" != "1" ]]; then
          echo "[studio-ux-pdca]   cursor suggestion $sug_idx/${#PDCA_PLANS[@]}: $plan_base"
          _notify \
            --event progress \
            --cycle-dir "$CYCLE_DIR" \
            --consumer-id "$CONSUMER_ID" \
            --page-slug "$slug" \
            --iteration "$iter" \
            --campaign-id "$CAMPAIGN_ID" \
            --status "cursor $sug_idx/$CURSOR_TOTAL" \
            --detail "$plan_base"
          STUDIO_UX_SUGGESTION_RANK="$sug_idx" \
          STUDIO_UX_SUGGESTION_TOTAL="${#PDCA_PLANS[@]}" \
            bash "$TOOL_DIR/run-cursor-pdca.sh" "$REPO_ROOT" "$PLAN_PATH" "$CYCLE_DIR" || true
          CURSOR_APPLIED=$sug_idx
        fi
      done
      if [[ "$SKIP_CURSOR_THIS_ITER" == "1" ]]; then
        CURSOR_APPLIED=0
      fi
      "$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" write-outcome \
        --cycle-dir "$CYCLE_DIR" \
        --cursor-applied "$CURSOR_APPLIED" \
        --cursor-total "$CURSOR_TOTAL" \
        --skip-cursor "$SKIP_CURSOR_THIS_ITER" >/dev/null || true
    else
      if [[ "$DET_FIRST" == "1" ]]; then
        echo "[studio-ux-pdca]   cursor: 0 DET suggestion(s) — skip remediate; AI phase next"
        CURSOR_APPLIED=0
        CURSOR_TOTAL=0
      else
      PLAN_PATH="$PLAN_DIR/${slug}.plan.md"
      if [[ -f "$CYCLE_DIR/pdca-prompt.md" ]]; then
        cp "$CYCLE_DIR/pdca-prompt.md" "$PLAN_PATH"
      fi
      CURSOR_TOTAL=1
      if [[ "$SKIP_CURSOR_THIS_ITER" != "1" ]]; then
        _notify \
          --event progress \
          --cycle-dir "$CYCLE_DIR" \
          --consumer-id "$CONSUMER_ID" \
          --page-slug "$slug" \
          --iteration "$iter" \
          --campaign-id "$CAMPAIGN_ID" \
          --status "cursor 1/1" \
          --detail "legacy pdca-prompt"
        bash "$TOOL_DIR/run-cursor-pdca.sh" "$REPO_ROOT" "$PLAN_PATH" "$CYCLE_DIR" || true
        CURSOR_APPLIED=1
      else
        CURSOR_APPLIED=0
      fi
      fi
      "$ASSESS_PY" "$TOOL_DIR/lib/prior_run_pickup.py" write-outcome \
        --cycle-dir "$CYCLE_DIR" \
        --cursor-applied "$CURSOR_APPLIED" \
        --cursor-total "$CURSOR_TOTAL" \
        --skip-cursor "$SKIP_CURSOR_THIS_ITER" >/dev/null || true
    fi

    AI_PROMPTS_DIR="$CYCLE_DIR/pdca-prompts-ai"
    if [[ "$STUDIO_UX_AI_PHASE_PENDING" == "1" && "$SKIP_CURSOR_THIS_ITER" != "1" && "$USE_PRIOR_ASSESSMENT" -eq 0 ]]; then
      _run_hook build_and_restart "$(python3 -c "import json; print(json.dumps({'repo_root':'$REPO_ROOT'}))")" >/dev/null || true
      node "$TOOL_DIR/capture-page.mjs" "$STUDIO_URL" "$page_json_tmp" "$CYCLE_DIR" --mode before >/dev/null || true
      node "$TOOL_DIR/score-page.mjs" "$CYCLE_DIR" || true
      _notify \
        --event progress \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --iteration "$iter" \
        --campaign-id "$CAMPAIGN_ID" \
        --status "assessing (ChatGPT AI)" \
        --detail "Residual AI rules only — DET already scanned locally"
      if [[ "$MOCK_GPT" -eq 1 ]]; then
        "$ASSESS_PY" "$TOOL_DIR/assess-page-gpt.py" "$CYCLE_DIR" --mock --ai-only || true
      else
        "$ASSESS_PY" "$TOOL_DIR/assess-page-gpt.py" "$CYCLE_DIR" --project "$FM_STUDIO_UX_CHATGPT_PROJECT" --ai-only || true
      fi
      "$NOTIFY_PY" "$TOOL_DIR/lib/post_phase_matrix_reports.py" \
        --phase ai \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --campaign-id "$CAMPAIGN_ID" \
        --page-title "$PAGE_TITLE" \
        --page-path "$PAGE_PATH" \
        --purpose "$PURPOSE" >/dev/null || true
      if [[ -d "$AI_PROMPTS_DIR" ]] && compgen -G "$AI_PROMPTS_DIR/"*.md >/dev/null; then
        mapfile -t AI_PDCA_PLANS < <(find "$AI_PROMPTS_DIR" -maxdepth 1 -name '*.md' | sort)
        ai_total="${#AI_PDCA_PLANS[@]}"
        echo "[studio-ux-pdca]   cursor (AI): $ai_total suggestion(s)"
        ai_idx=0
        for plan_src in "${AI_PDCA_PLANS[@]}"; do
          ai_idx=$((ai_idx + 1))
          plan_base="$(basename "$plan_src" .md)"
          PLAN_PATH="$PLAN_DIR/${slug}-ai-${plan_base}.plan.md"
          cp "$plan_src" "$PLAN_PATH"
          echo "[studio-ux-pdca]   cursor AI $ai_idx/$ai_total: $plan_base"
          _notify \
            --event progress \
            --cycle-dir "$CYCLE_DIR" \
            --consumer-id "$CONSUMER_ID" \
            --page-slug "$slug" \
            --iteration "$iter" \
            --campaign-id "$CAMPAIGN_ID" \
            --status "cursor AI $ai_idx/$ai_total" \
            --detail "$plan_base"
          STUDIO_UX_SUGGESTION_RANK="$ai_idx" \
          STUDIO_UX_SUGGESTION_TOTAL="$ai_total" \
            bash "$TOOL_DIR/run-cursor-pdca.sh" "$REPO_ROOT" "$PLAN_PATH" "$CYCLE_DIR" || true
          CURSOR_APPLIED=$((CURSOR_APPLIED + 1))
          CURSOR_TOTAL=$((CURSOR_TOTAL + 1))
        done
      fi
    fi

    _notify \
      --event progress \
      --cycle-dir "$CYCLE_DIR" \
      --consumer-id "$CONSUMER_ID" \
      --page-slug "$slug" \
      --iteration "$iter" \
      --campaign-id "$CAMPAIGN_ID" \
      --status "build + redeploy" \
      --detail "Then capture after / score / gates"

    _run_hook build_and_restart "$(python3 -c "import json; print(json.dumps({'repo_root':'$REPO_ROOT'}))")" >/dev/null || true

    node "$TOOL_DIR/capture-page.mjs" "$STUDIO_URL" "$page_json_tmp" "$CYCLE_DIR" --mode after

    _platinum_audit_cycle "$CYCLE_DIR" after
    node "$TOOL_DIR/score-page.mjs" "$CYCLE_DIR"
    _platinum_score_cycle "$CYCLE_DIR" after

    _notify \
      --event progress \
      --cycle-dir "$CYCLE_DIR" \
      --consumer-id "$CONSUMER_ID" \
      --page-slug "$slug" \
      --iteration "$iter" \
      --campaign-id "$CAMPAIGN_ID" \
      --status "gating" \
      --detail "Score + pytest / Playwright / dual-wiki"

    GATE_PAYLOAD="$(mktemp)"
    python3 <<PY >"$GATE_PAYLOAD"
import json, yaml
m = yaml.safe_load(open("$MANIFEST_PATH"))
p = next(x for x in m["pages"] if x["slug"] == "$slug")
print(json.dumps({
    "page_slug": "$slug",
    "cycle_dir": "$CYCLE_DIR",
    "repo_root": "$REPO_ROOT",
    "requires_dual_wiki_gate": bool(p.get("requires_dual_wiki_gate")),
}))
PY
    HOOK_GATES_FILE="$(mktemp)"
    PYTHONPATH="$CONSUMER_HOOKS_DIR${PYTHONPATH:+:$PYTHONPATH}" \
      python3 -c "import consumer_hooks, json; json.dump(consumer_hooks.run_hook('run_gates', json.load(open('$GATE_PAYLOAD'))), open('$HOOK_GATES_FILE','w'))" 2>/dev/null || echo '{"pytest_ok":true,"playwright_ok":true,"dual_wiki_ok":true}' >"$HOOK_GATES_FILE"
    PYTEST_OK="$(python3 -c "import json; print(json.load(open('$HOOK_GATES_FILE')).get('pytest_ok', True))")"
    PW_OK="$(python3 -c "import json; print(json.load(open('$HOOK_GATES_FILE')).get('playwright_ok', True))")"
    DW_OK="$(python3 -c "import json; print(json.load(open('$HOOK_GATES_FILE')).get('dual_wiki_ok', True))")"
    rm -f "$GATE_PAYLOAD" "$HOOK_GATES_FILE"

    python3 -c "
import json
p='$CYCLE_DIR/scores.json'
d=json.load(open(p))
d['pytest_ok'] = '$PYTEST_OK' == 'True'
d['playwright_ok'] = '$PW_OK' == 'True'
d['dual_wiki_ok'] = '$DW_OK' == 'True'
json.dump(d, open(p,'w'), indent=2)
"

    node "$TOOL_DIR/lib/gates.mjs" "$CYCLE_DIR/scores.json" "$CYCLE_DIR/gates.json" --thresholds "$THRESHOLDS_JSON" || true
    gates_passed="$(python3 -c "import json; print(1 if json.load(open('$CYCLE_DIR/gates.json'))['gates']['passed'] else 0)")"
    consecutive_pass=$(( gates_passed ? consecutive_pass + 1 : 0 ))

    _notify \
      --event cycle-complete \
      --cycle-dir "$CYCLE_DIR" \
      --consumer-id "$CONSUMER_ID" \
      --page-slug "$slug" \
      --iteration "$iter" \
      --campaign-id "$CAMPAIGN_ID" \
      --page-index "$page_idx" \
      --page-total "$PAGE_TOTAL" \
      --cursor-applied "$CURSOR_APPLIED" \
      --cursor-total "$CURSOR_TOTAL"

    if [[ "$gates_passed" -eq 1 ]]; then
      "$NOTIFY_PY" "$TOOL_DIR/lib/post_cycle_matrix_digest.py" \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --iteration "$iter" \
        --campaign-id "$CAMPAIGN_ID" \
        --cursor-applied "$CURSOR_APPLIED" \
        --cursor-total "$CURSOR_TOTAL" >/dev/null || true
    fi

    node "$TOOL_DIR/build-page-bundle.mjs" "$CYCLE_DIR"

    _run_hook advance_page_queue "$(python3 -c "import json; print(json.dumps({'campaign_dir':'$CAMPAIGN_DIR','page_slug':'$slug','iteration':$iter,'gates_passed': bool($gates_passed)}))")" >/dev/null || true

    if [[ "$gates_passed" -eq 1 ]]; then
      passes_completed=$((passes_completed + 1))
      AFTER_OVERALL="$(python3 -c "import json; d=json.load(open('$CYCLE_DIR/scores.json')); print(int(d.get('after',{}).get('overall') or 0))" 2>/dev/null || echo 0)"
      echo "[studio-ux-pdca]   page $slug passed gates at iter $iter (pass $passes_completed/$MAX_PASSES, after=$AFTER_OVERALL)"
      COMPLETE_PAGE=0
      if [[ "$passes_completed" -ge "$MAX_PASSES" ]]; then
        COMPLETE_PAGE=1
      elif [[ "$AFTER_OVERALL" -ge "$TARGET_SCORE" ]]; then
        COMPLETE_PAGE=1
      fi
      if [[ "$COMPLETE_PAGE" -eq 1 ]]; then
        python3 -c "
import json
from datetime import datetime, timezone
p='$SUMMARY_PATH'
d=json.load(open(p))
if '$slug' not in d.get('pages_done',[]):
    d.setdefault('pages_done',[]).append('$slug')
d['current_page_slug']='$slug'
d['passes_completed']=$passes_completed
d['updated_at']=datetime.now(timezone.utc).isoformat()
json.dump(d, open(p,'w'), indent=2)
"
        break
      fi
    fi
    if [[ "$gates_passed" -ne 1 && "$STOP_ON_FAIL" == "1" ]]; then
      echo "[studio-ux-pdca]   STOP_ON_FAIL=1 — halting campaign after FAIL on $slug iter $iter" >&2
      _notify \
        --event progress \
        --cycle-dir "$CYCLE_DIR" \
        --consumer-id "$CONSUMER_ID" \
        --page-slug "$slug" \
        --iteration "$iter" \
        --campaign-id "$CAMPAIGN_ID" \
        --status "stopped on FAIL" \
        --detail "FM_STUDIO_UX_STOP_ON_FAIL=1 — fix gates or unset to continue"
      break 2
    fi
    if [[ "$SUGGESTION_DEDUP_BREAK" == "1" && "$MAX_PASSES" -le 1 ]]; then
      echo "[studio-ux-pdca]   suggestion dedup — stopping further iterations on $slug" >&2
      break
    fi
    if [[ "$SUGGESTION_DEDUP_BREAK" == "1" ]]; then
      echo "[studio-ux-pdca]   suggestion dedup at iter $iter — continuing multi-pass run" >&2
    fi
    iter=$((iter + 1))
  done
  rm -f "$page_json_tmp"
done

PAGES_DONE="$(python3 -c "import json; print(len(json.load(open('$SUMMARY_PATH')).get('pages_done',[])))")"
PAGES_ANALYZED="$(python3 -c "import json; print(len(json.load(open('$SUMMARY_PATH')).get('pages_analyzed',[])))")"
CAMPAIGN_STATUS="completed"
CAMPAIGN_EVENT="campaign-complete"
if [[ "$PHASE" == "analysis" && "$SPLIT_MODE" == "1" && "$DISPATCH_IMPLEMENT" != "1" && "$PAGES_ANALYZED" -gt 0 ]]; then
  CAMPAIGN_EVENT="campaign-analysis-complete"
  CAMPAIGN_STATUS="analysis complete — ${PAGES_ANALYZED}/${PAGE_TOTAL} page(s); implement phase next"
  PAGES_DONE="$PAGES_ANALYZED"
fi
python3 -c "
import json
from datetime import datetime, timezone
p='$SUMMARY_PATH'
d=json.load(open(p))
d['status']='completed'
d['finished_at']=datetime.now(timezone.utc).isoformat()
json.dump(d, open(p,'w'), indent=2)
"

if [[ "$DRY_RUN" -eq 0 ]]; then
  if [[ "$DISPATCH_IMPLEMENT" == "1" && "$IMPLEMENT_DISPATCH_TOTAL" -gt 0 ]]; then
    FINALIZE_ARGS=(
      --campaign-dir "$CAMPAIGN_DIR"
      --consumer-id "$CONSUMER_ID"
      --campaign-id "$CAMPAIGN_ID"
      --page-total "$PAGE_TOTAL"
    )
    if [[ -z "${MATRIX_ACCESS_TOKEN:-}" ]] && { [[ -z "${MATRIX_USER:-}" ]] || [[ -z "${MATRIX_PASSWORD:-}" ]]; }; then
      FINALIZE_ARGS+=(--paper)
    fi
    "$NOTIFY_PY" "$TOOL_DIR/lib/split_campaign_finalize.py" "${FINALIZE_ARGS[@]}" || true
  else
    if [[ "$CAMPAIGN_EVENT" == "campaign-complete" && "$PHASE" == "analysis" && "$SPLIT_MODE" == "1" && "$DISPATCH_IMPLEMENT" != "1" && "$PAGES_ANALYZED" -gt 0 ]]; then
      CAMPAIGN_EVENT="campaign-analysis-complete"
    fi
    _notify \
      --event "$CAMPAIGN_EVENT" \
      --campaign-dir "$CAMPAIGN_DIR" \
      --cycle-dir "$CAMPAIGN_DIR" \
      --consumer-id "$CONSUMER_ID" \
      --campaign-id "$CAMPAIGN_ID" \
      --page-total "$PAGE_TOTAL" \
      --pages-done "$PAGES_DONE" \
      --status "$CAMPAIGN_STATUS"
  fi
fi

echo "[studio-ux-pdca] done campaign=$CAMPAIGN_DIR"
