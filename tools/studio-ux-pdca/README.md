# Studio UX PDCA harness (Kitchen Sink)

Page-by-page Studio UX rewrite pipeline for Forge Studio SPAs (Forge Market first).

## Workcell split (v2)

| Workcell | Script | Phase |
|----------|--------|-------|
| `ux_improver_worker` | `run-studio-ux-analysis.sh` | capture → GPT → `IMPLEMENT?` jobs |
| `implementation_worker` | `run-studio-ux-implement.sh` | implementation worker: Cursor → build → gates |
| `studio_ux_pdca_worker` | `run-studio-ux-pdca-loop.sh` | **Deprecated** monolith (`FORGE_STUDIO_UX_MONOLITH=1`) |

Element grammar: forge-platform `docs/workcells/studio-ux-element-protocol.md`. Prompt pack: `docs/prompts/studio-ux-workcell-split-pdca/`.

## Enterprise app UX rules (canonical)

| Doc / artifact | Role |
|----------------|------|
| [`docs/design/forge-enterprise-app-ux-standard.md`](../../docs/design/forge-enterprise-app-ux-standard.md) | Operator SPA standard (shell, ENT.APP.01–10, control tables) |
| [`docs/design/enterprise-app/README.md`](../../docs/design/enterprise-app/README.md) | ENT.APP YAML principle contracts |
| [`docs/design/ux-audit/enterprise-app-ux-rules.md`](../../docs/design/ux-audit/enterprise-app-ux-rules.md) | Rule catalog + PDCA mapping |
| [`lib/enterprise-app-ruleset.json`](lib/enterprise-app-ruleset.json) | **Closed pack** for GPT + scorer (`DET.STUDIO.*` + `DET.APP.*` / `DET.FORM.*` / `AI.APP.*`) |
| [`lib/load-ruleset.mjs`](lib/load-ruleset.mjs) / [`lib/load_ruleset.py`](lib/load_ruleset.py) | Prompt appendix + `rule_id` validation |

Handbook pages: `docs/design/ux-audit/rule-pages/det-studio-*.md` → showcase `ux-audit-rules/det-studio-*.html` after `build-showcase.py`.

## UX lanes (v2 schema)

Four scoped assessment lanes replace the old layout/controls/polish ordering-only model:

| Lane | Focus |
|------|--------|
| `layout` | Job budget, tabs, IA remounts |
| `flow` | Selection→action, persistence, staleness, multi-step scenarios |
| `component` | Button budgets, states, primitive markers, glossary a11y |
| `polish` | Copy, empty-state usefulness, enterprise feel |

| Env / flag | Effect |
|------------|--------|
| `STUDIO_UX_PER_LANE=1` (default) | Run four assess passes per page (`--ux-lane` each) |
| `--ux-lane layout\|flow\|component\|polish` | Single-lane assess |
| `--single-lane` | Legacy single mixed assess |
| `STUDIO_UX_MAX_SUGGESTIONS_PER_LANE` | Budget per lane (default layout/flow/component=3, polish=2) |
| `scenario-sequence.json` | Multi-step capture for flow lane (`steps[]` in page manifest) |

Rules declare `uxLane` + `auditLane` in [`lib/enterprise-app-ruleset.json`](lib/enterprise-app-ruleset.json) (`schemaVersion` 2).

## Assessment checklist (density / IA)

Prompt: `prompts/assess-studio-ux.txt` (includes injected ruleset table). **Platinum scorer:** `score-studio-platinum.mjs` (DET + AI findings via log-penalty model). Legacy deterministic: `score-page.mjs` (facts from `capture-page.mjs`).

| Env | Default (split mode) | Effect |
|-----|---------------------|--------|
| `FM_STUDIO_UX_PLATINUM_SCORE` | `1` when `FM_STUDIO_UX_SPLIT_MODE=1` | Run audit + platinum scorer; strip GPT authoritative scores |
| `FORGE_UX_AI_MERGE_INTO_SCORE` | `1` | Merge scoreable AI findings into platinum overall |
| `STUDIO_UX_PDca_DET_RULES` | `core` | DET rule pack for `audit-pdca-page.mjs` (`core` \| `full`) |
| `FM_STUDIO_UX_PLATINUM_SCORE=0` | — | Rollback to legacy GPT + `score-page.mjs` only |

| Check / axis | Fail when |
|--------------|-----------|
| `DET.STUDIO.TITLE_NAV_MATCH` / `page_identity` | Page H1 ≠ active rail label (issuer hub `/companies/:symbol` exempt — legal name H1 may differ from parent rail) |
| `DET.STUDIO.JOB_BUDGET` / `job_budget` | Many H2s without `[role=tablist]`; competing jobs above fold |
| `DET.BUTTON.GROUP.MAX` / `control_density` | Action row with >3 visible buttons |
| `DET.APP.PRIMARY_CTA` | >1 non-ghost primary `.fc-btn` |
| `DET.STUDIO.MECHANISM_LEAD` / `human_outcome` | Lead is harvest/API/mechanism without outcome verbs |
| `DET.STUDIO.FULLPAGE_SHOT` | Screenshot height ≈ viewport only (nested scroll not expanded) |
| `wiki_functionality` | Only weighted on wiki/graph pages |

GPT findings must cite rule IDs when applicable and pick `suggested_ks_component` from the closed list (`Svc`, `Ftb`, `Sab`, Cap panels, existing `studio-ui/src/ks/` wrappers). GPT emits **≤5** ranked `prioritized_suggestions` per cycle with structured `plan[]`, `do[]`, `check[]`, `adjust[]` fields; the harness validates, renders `pdca-prompts/01-*.md` … `05-*.md` locally, and runs the Cursor agent once per suggestion (highest uplift first).

## Three prompt families

| Family | Location | Role |
|--------|----------|------|
| **Studio ChatGPT assess** | `prompts/assess-studio-ux.txt` + `includes/` + ruleset appendix | CDP ChatGPT UX review → structured JSON suggestions |
| **Composer PDCA packs** | `docs/prompts/studio-ux-gpt-pdca/` | Mechanical harness improvements (this campaign) |
| **Website AI audit** | `tools/website-ux-auditor/` (`AI.*` prompts) | Public site parity — **not** used for Studio SPAs |

Capture expands nested scroll roots (e.g. `main.fc-main`) so ChatGPT receives a full-length PNG. Set `KS_PUBLIC_BASE` (default `https://ks.forgesdlc.com`) for showcase deep links; handbook pages live under `{KS_PUBLIC_BASE}/cases/showcase/ux-audit-rules.html` (injected via ruleset appendix only).

## Quick start (Forge Market)

```bash
cd forge-market
./scripts/fm-studio-ux-pdca/run-fm-studio-ux-pdca.sh --dry-run
./scripts/fm-studio-ux-pdca/run-fm-studio-ux-pdca.sh --max-pages 2 --mock-gpt

# Live ChatGPT (no --mock-gpt); prefer server-only Studio on :9792
SKIP_CURSOR_AGENT=1 FM_STUDIO_UX_SKIP_RESTART=1 \
  ./scripts/fm-studio-ux-pdca/run-fm-studio-ux-pdca.sh \
  --max-pages 1 --max-iterations-per-page 1
```

Confirm `assessment.json` has `"_source": "chatgpt"` on live runs (fail-closed; no silent mock).

## Layout

| Path | Role |
|------|------|
| `run-studio-ux-pdca-loop.sh` | Dev/bootstrap orchestrator (monolith; `--phase full|analysis|implement`) |
| `run-studio-ux-analysis.sh` | Analysis-only wrapper (`FM_STUDIO_UX_PHASE=analysis`, `--analysis-only`) |
| `run-studio-ux-e2e.sh` | **Preferred E2E** — wraps `run-split-campaign.sh` (analysis → implement → `CAMPAIGN DONE`) |
| `run-studio-ux-implement-campaign.sh` | Resume implement phase for an existing campaign (pending jobs → compare images → finalize) |
| `run-split-campaign.sh` | Full-app split campaign: analysis (all pages) → implement (**all ranks**, manifest order) → `CAMPAIGN DONE` |
| `run-studio-ux-implement.sh` | Implement one `implement-job.json` |
| `capture-page.mjs` | Playwright full-scroll screenshot + DOM snapshot |
| `assess-page-gpt.py` | ChatGPT CDP assessment → `assessment.json` |
| `run-cursor-pdca.sh` | Cursor `agent` invocation |
| `score-page.mjs` | Deterministic DET density/IA scoring |
| `lib/gates.mjs` | Score threshold evaluation |

Consumer repos may pass **`playwright_test_glob`** per manifest page; `gates.sh` runs `api-smoke` plus the manifest glob. On ChatGPT timeout the loop retries once, then falls back to actionable prior-run pickup when available.
| `lib/enterprise-app-ruleset.json` | Closed DET/AI pack for enterprise apps |
| `lib/load-ruleset.mjs` | Ruleset loader (Node) |
| `lib/load_ruleset.py` | Ruleset loader (Python / GPT) |
| `lib/validate_suggestions.py` | Cap/warn on structured suggestions before emit |
| `lib/emit_pdca_prompts.py` | Render `pdca-prompts/` from structured fields |
| `prompts/includes/` | Page-type includes (`studio_ops`, `wiki_graph`) |
| `prompts/examples/` | Good/bad few-shot suggestion shapes |
| `notify-matrix.py` | Matrix cycle / progress / campaign summaries (rich Element HTML, notify-only) |
| `matrix_page_choice.py` | Matrix pickup vs fresh gate |
| `matrix_suggestion_choice.py` | Matrix suggestion approval gate (interactive mode) |
| `lib/suggestion_approval.py` | Parse approval replies + filter plans |
| `lib/page-manifest.schema.json` | Manifest JSON Schema |

## Workbench output

```
workbench/studio-ux-pdca/<consumer_id>/<campaign-id>/
  manifest-snapshot.yaml
  campaign-summary.json
  pages/<slug>/iter-001/{before.png,after.png,assessment.json,prioritized-suggestions.json,pdca-prompts/01-*.md,...}
```

## Matrix / Element (human channel)

Two reply gates use the campaign thread in `#studio-ux`:

1. **Pickup vs fresh** (`matrix_page_choice.py`) — before ChatGPT when prior unimplemented suggestions exist.
2. **Suggestion approval** (`matrix_suggestion_choice.py`) — **interactive mode only** (`FM_STUDIO_UX_MODE=interactive`) after ChatGPT, before Cursor.

Default **auto** mode runs unattended (improved dedup + issuer-route scoring). Use interactive when you want to prioritize ideas before code changes.

```bash
export FM_STUDIO_UX_MATRIX_ROOM_ID='#studio-ux:matrix.forgedc.net'

# Interactive — approve in Matrix before Cursor
FM_STUDIO_UX_MODE=interactive \
  ./scripts/fm-studio-ux-pdca/run-fm-studio-ux-pdca.sh \
  --page-slug graph-default --max-iterations-per-page 1

# CI / dry-run bypass (no Matrix wait)
FM_STUDIO_UX_MODE=interactive FM_STUDIO_UX_APPROVAL_PRESET=1,3 \
  ./scripts/fm-studio-ux-pdca/run-fm-studio-ux-pdca.sh --mock-gpt --max-pages 1
```

**Approval replies:** `approve all` · `approve 1,3` · `reorder 3,1,2 then approve all` · `skip` / `reject` / `none` · `fresh`

**Pickup replies:** `pickup` · `fresh` / `overt`

Events: campaign start/done; **one live status message per cycle** (edited in place for progress); **before/after compare image** (blurred “after” + ETA while Cursor runs); cycle complete swaps in the real after screenshot.

## Environment

| Variable | Purpose |
|----------|---------|
| `SKIP_CURSOR_AGENT=1` | Skip Cursor implementation step |
| `SKIP_GPT_ASSESSMENT=1` | Use mock assessment (explicit only) |
| `CDP_URL` | Edge CDP for ChatGPT |
| `FM_STUDIO_UX_CHATGPT_PROJECT` | ChatGPT sidebar project (default `Forge Market`; do not reuse `FI_UPLIFT_CHATGPT_PROJECT`) |
| `KS_PUBLIC_BASE` | Public KS showcase origin for prompt links |
| `REQUIRE_SCREENSHOT_ATTACH=1` | Fail if full-page PNG cannot attach (default on) |
| `FORGE_LCDL_CDP_SELECTIVE_ATTACH=0` | Use full Playwright CDP (required for screenshot upload; assess sets this by default) |
| `MATRIX_HOMESERVER` / `MATRIX_ACCESS_TOKEN` / `FM_STUDIO_UX_MATRIX_ROOM_ID` | Matrix notify (prefer `#studio-ux`; falls back to `#studio-ux:matrix.forgedc.net`) |
| `MATRIX_STUDIO_UX_ROOM` | Alternate room env if `FM_STUDIO_UX_MATRIX_ROOM_ID` unset |
| `FM_STUDIO_UX_STOP_ON_FAIL=1` | Halt campaign after a gate FAIL (default continues) |
| `FM_STUDIO_UX_MODE` | `auto` (default) or `interactive` (Matrix approval before Cursor) |
| `FM_STUDIO_UX_APPROVAL_PRESET` | Bypass Matrix wait: `approve-all`, `1,3`, `none` |
| `FM_STUDIO_UX_APPROVAL_TIMEOUT_SEC` | Interactive approval wait (default 900; timeout → `none`) |
| `FM_STUDIO_UX_APPROVAL_DEFAULT` | On timeout: `none` (default) or `approve-all` |
| `FM_STUDIO_UX_SPLIT_MODE` | `1` for split analysis (queues IMPLEMENT?; implement phase separate) |
| `STUDIO_UX_IMPLEMENT_COMPACT_ELEMENT` | `1` (default in split) — compact IMPLEMENT? cards in Element |
| `FM_STUDIO_UX_PICKUP_TIMEOUT_SEC` | Pickup choice wait (default 900) |
| `FM_STUDIO_UX_FORCE_SECOND_ITER=1` | Re-run iteration 2 even after iter-1 gate PASS |
| `FM_STUDIO_UX_PLAYWRIGHT_RETRY=0` | Disable single Playwright retry in consumer `run_gates` |
| `FM_STUDIO_UX_MAX_PAGES` | Cap pages per run |
| `FM_STUDIO_UX_MAX_ITERATIONS_PER_PAGE` | Cap iterations per page (default 5) |
| `STUDIO_UX_MAX_SUGGESTIONS_PER_CYCLE` | Max ranked GPT suggestions + Cursor runs per iteration (default 5) |
| `STUDIO_UX_DESCRIPTION_MAX_CHARS` | Truncate `description.md` in GPT prompt (default 8000) |
| `STUDIO_UX_CURSOR_ETA_SEC` | Per-suggestion Cursor ETA for Matrix compare placeholder (default 180) |
| `STUDIO_UX_MATRIX_PANEL_WIDTH` | Max width per before/after panel in Element composite (default **960**) |
| `STUDIO_UX_MATRIX_PANEL_HEIGHT` | Max height per panel (default **1080**) |
| `STUDIO_UX_MATRIX_COMPARE_SOURCE` | `viewport` (default), `full`, or `auto` — viewport uses first-screen PNG for sharper chat images |
| `STUDIO_UX_BUILD_ETA_SEC` | Build/capture overhead in ETA (default 120) |
| `STUDIO_UX_GPT_ETA_SEC` | ChatGPT assessment ETA hint (default 90) |

## Add a new Studio consumer

1. Add `scripts/<product>-studio-ux-pdca/pages.manifest.yaml`
2. Implement `consumer_hooks.py` (see forge-market adapter)
3. Run: `./run-studio-ux-pdca-loop.sh <repo> <manifest>`

## Run tests

```bash
cd tools/studio-ux-pdca
python3 -m pytest lib/test_emit_validate.py lib/test_matrix_messages.py lib/test_matrix_compare_image.py lib/test_matrix_suggestion_choice.py -q
# or: python3 lib/test_matrix_messages.py -q
# or: python3 lib/test_matrix_suggestion_choice.py -q
node --test lib/enterprise-app-ruleset.test.mjs
```

## lmeta

Canonical flows live in **forge-cdp-manager** `flows/studio-ux-pdca/`; mirrors under `lmeta/units/studio-ux-pdca/`.

Platform workcell: `studio_ux_pdca_worker` — see forge-platform `docs/workcells/studio-ux-pdca-worker.md`.
