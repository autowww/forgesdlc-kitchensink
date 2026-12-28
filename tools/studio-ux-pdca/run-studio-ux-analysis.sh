#!/usr/bin/env bash
# Analysis-only Studio UX loop (no Cursor).
set -euo pipefail
TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BRIDGE_ENV="${FORGE_CURSOR_BRIDGE_ENV:-$HOME/Code/forge-cursor-bridge/.env}"
if [[ -f "$BRIDGE_ENV" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$BRIDGE_ENV"
  set +a
fi
export FM_STUDIO_UX_MATRIX_ROOM_ID="${FM_STUDIO_UX_MATRIX_ROOM_ID:-${MATRIX_STUDIO_UX_ROOM:-${MATRIX_CURSOR_ROOM:-!XpWhlVkoxnjDQHvYlX:matrix.forgedc.net}}}"
export FORGE_STUDIO_UX_CURSOR_MODEL="${FORGE_STUDIO_UX_CURSOR_MODEL:-${AGENT_MODEL:-composer-2.5}}"
exec env FM_STUDIO_UX_PHASE=analysis "$TOOL_DIR/run-studio-ux-pdca-loop.sh" "$@" --analysis-only
