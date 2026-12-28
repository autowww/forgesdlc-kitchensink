#!/usr/bin/env bash
# Split workcell remediation — delegates to full PDCA loop (5 passes) with Matrix handoff.
# Analysis/implement phases post ASSESSMENT BRIEF + IMPLEMENT START/DONE to #studio-ux.
set -euo pipefail
TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$TOOL_DIR/run-studio-ux-remediation-campaign.sh" "$@"
