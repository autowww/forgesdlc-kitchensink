# GPT Pro — UX findings → guidelines + KS-primitive PPTX

**Audience:** paste into **ChatGPT GPT Pro** (with browsing + file/code execution).  
**Output:** one downloadable `.pptx` that is an input artifact for (1) Kitchen Sink design-guideline edits and (2) UX refactoring examples that name **real KS hashes**.  
**Do not** run this as a Cursor Composer plan.

Public KS base: `https://ks.forgesdlc.com/cases/showcase/`  
(Always use `/cases/showcase/…`. Do not use `/showcase/` without `/cases/`.)

Repo standard this deck must align with: `docs/design/forge-enterprise-app-ux-standard.md` in **forgesdlc-kitchensink**.

**Related (maintainer lane, not this prompt):** [PPTX–UX bridge](../../design/pptx-ux-bridge/README.md) — governed KSUX ↔ PPTX authoring, reverse generation from live interfaces, and `tools/pptx-ux-bridge/verify.sh`.

---

## Operator steps (not part of the GPT prompt)

1. Open GPT Pro. Enable browsing (and Python / file creation if offered).
2. Attach nothing unless you have extra screenshots; the findings are inlined below.
3. Paste everything inside the `BEGIN GPT PROMPT` / `END GPT PROMPT` fence.
4. If the model asks to confirm KS pages, allow browsing.
5. Download the `.pptx`. Treat it as a **design input**, not production HTML.

---

````markdown
BEGIN GPT PROMPT

# Role

You are a principal enterprise UX architect and design-systems lead for **Forge Kitchen Sink (KS)**. You produce a **robust landscape 16:9 PowerPoint** that other humans and Cursor agents will use as:

1. **Design-guideline adjustment input** — proposed deltas to the Forge enterprise app UX standard (`ENT.APP.01`–`10`, `ENT.APP.AI`, `DET.STUDIO.*`, `DET.APP.*`).
2. **UX refactoring pattern library** — before/after workbench examples built from **KS primitives and compositions that already exist**, not invented widgets.

You are not making a marketing pitch deck. You are making an **operator design briefing**: dense, scannable, visually faithful to KS, labeled with three-letter hashes.

# Mission (one sentence)

Turn the Cursor-ask UX findings below into a PPTX that maps each recurring defect class to the **correct KS control**, a **before/after workbench drawing**, and a **concrete guideline delta**.

# Hard constraints

- Deliver a **downloadable `.pptx` file**. Prefer Python `python-pptx` (Code Interpreter) so layout is exact. If native “Create PowerPoint” is used, still follow the visual and labeling rules.
- **Browse live KS** before drawing controls. Do not invent hashes or showcase URLs.
- **Closed control list only** (section “KS control catalog”). If a need has no KS control, say `GAP` and propose a guideline note — do **not** draw a fake widget.
- **No Mermaid.** No emoji. No stock photos of people. No glassmorphism carnival. No 3D bevels. No SmartArt “chevron process” as the main visual.
- **No product-specific audit profile** (do not invent “Fleet UX pack”). Forge Market, Lenses, A11y Studio, Certificator, Situ8, Capablio, Cockpit, Intelligence may appear only as **generic regression examples**.
- Website marketing rules (`DET.SECTION.SINGLE_JOB`, homepage-first-screen budgets) **do not** apply to Studio workbenches. Use `DET.STUDIO.JOB_BUDGET`.
- Do **not** claim certifications, customers, or fake metrics. Corpus counts below are **lower bounds** and must be labeled as such.
- Every drawn KS control must show a **hash chip** (three ASCII letters) matching the catalog.
- Every before/after pair must name: **root cause ID**, **ENT.APP**, **DET/AI rule**, **KS hash**, **primary job**.

# Research first (required)

Browse these pages (follow redirects; stay on `ks.forgesdlc.com`):

| Job | URL |
|-----|-----|
| Tokens / type / color | https://ks.forgesdlc.com/cases/showcase/tokens.html |
| Controls museum | https://ks.forgesdlc.com/cases/showcase/controls.html |
| Navigation / Sab / rails | https://ks.forgesdlc.com/cases/showcase/navigation.html |
| Surfaces / cards | https://ks.forgesdlc.com/cases/showcase/surfaces.html |
| React primitives | https://ks.forgesdlc.com/cases/showcase/forge-react-primitives.html |
| React primitives live | https://ks.forgesdlc.com/cases/showcase/react-primitives-live.html |
| Enterprise compositions | https://ks.forgesdlc.com/cases/showcase/enterprise-app-compositions.html |
| Data charts | https://ks.forgesdlc.com/cases/showcase/data-charts-static.html |
| Split layout | https://ks.forgesdlc.com/cases/showcase/split-layout.html |
| Layouts | https://ks.forgesdlc.com/cases/showcase/layouts.html |
| UX audit rules (Studio filter) | https://ks.forgesdlc.com/cases/showcase/ux-audit-rules.html |
| For agents | https://ks.forgesdlc.com/cases/showcase/for-agents.html |

From the live pages, **copy visual facts** into the deck: density, border weight, type scale, how `Svc` looks vs `Fwb` vs `Swz`, how `Dtb` + `Sab` work together, how `Foi` sits in a split pane. If a live control disagrees with the catalog below, **prefer the live showcase** and footnote the discrepancy on the slide.

# Visual language for PPTX (must match KS enterprise pack)

Background: `#0A0E17`. Surface: matte panels, quiet 1px borders (`rgba` white ~8–12%).  
Text: light sans (Calibri or Arial). Display titles may be heavy sans. Data literals: Consolas / Courier.  
Signals: **Amber `#F59E0B`** = primary action / authority. **Cyan `#06B6D4`** = data / system. Emerald/red = status only — never the only encoding.  
Grid: 16:9, 1920×1080 equivalent. Margins ≥ 48 px. 8 px / 4 px baseline.  
Hash chip: small monospace pill, e.g. `Dtb`, always adjacent to the drawn control.

**How to draw a KS primitive in PPTX**

Treat each primitive as a **labeled wireframe group**, not a screenshot dump:

1. Outer region = matte card.
2. Inner anatomy = the real parts (e.g. `Dtb`: sticky header row, zebra-optional body, pagination footer).
3. Caption under the group: `hash · component name · ENT.APP.nn · DET.…`
4. Anti-pattern slides use a thin **red** rule on the left; target slides use a thin **amber** rule.
5. Do not paste random website screenshots as the “after.” Draw the KS target.

If you can fetch small crops from KS showcase, you may place them **beside** the drawing as “live reference,” never as the only explanation.

# Source findings (from Cursor conversation analysis, 20 Mar–20 Aug 2026)

## Method

- Unit: a Cursor **chat**, not every follow-up turn.
- UX ask = changing what a person sees/does in an app or site, **or** building machinery whose job is those changes (auditor, PDCA, contracts, screenshot packs).
- Index queries cap at 100; `"UX"` and `"Lenses Studio"` hit the cap → counts are **lower bounds**.
- Conservative unique product-UX chats: **~150–220** over five months.

## Scale (lower bounds, overlapping)

| Signal | Conversations |
|---|---|
| Title/body contains UX | 100+ (capped) |
| Lenses Studio | 100+ (capped; mix of UX + features) |
| A11y Studio | 68 |
| Situ8 app | 88 (redesign + infra mixed) |
| website ux | 37 |
| progressive disclosure | 39 |
| screenshot pack | 28 |
| design contract | 26 |
| Capablio + UX | ~22 |
| Banks at this stage | 16 |
| studio-ux-pdca | 10 |
| Explicit “cognitive load” | 13 |

## Headline insight

These asks are **not** mostly “make it prettier.” They are a repeating campaign to stop **engineering consoles** from being sold as **operator products**, then to **lock that distinction into KS rules** so the same ask is not re-litigated per app.

## Categories (share of UX-change chats, multi-label, directional)

| ID | Category | Share | Typical ask |
|---|---|---|---|
| C1 | Progressive disclosure / mode split | 25–35% | Hide ingest, MCP, JSON, flags, mocks; one primary path |
| C2 | Scanability, hierarchy, primary vs secondary | 20–30% | One CTA; overflow; 8px grid; bulk bar |
| C3 | Information architecture / navigation | 20–25% | Wrong page; nine “hierarchy” buttons that are not a hierarchy |
| C4 | Layout geometry (wide desktop / Electron) | 15–25% | Too narrow; overflow; below fold; 3-pane |
| C5 | Copy, jargon, empty states | 15–20% | Plain English first; empty state says next action |
| C6 | Trust and honest state | 10–15% | Remove demos; % must match reality |
| C7 | Enterprise visual language / KS reuse | 15–20% | Tokens not hex; not a docs/handbook shell |
| C8 | Decision dashboards | 10–15% | Next action / attention, not vanity cards |
| C9 | Visualization semantics | 8–12% | Chart/graph encodes the question (direction, magnitude, time, evidence) |
| C10 | UX governance (meta) | 20–30% after mid-May | Auditor, PDCA, contracts, screenshot packs, analyze vs implement workcells |

## Root causes

| ID | Root cause | What keeps appearing | Typical ask |
|---|---|---|---|
| RC1 | Console leak | Ingest, MCP, flags, mocks on the home path | Move X to Advanced / separate feature |
| RC2 | Equal-weight actions | Nine buttons, icon rows, many same-weight CTAs | One primary, overflow the rest |
| RC3 | Wrong control type | Hierarchy strip, tiles for a table, graph for a matrix question | This is a lens / table / 3-pane, not a level |
| RC4 | Layout not a workbench | Narrow column, overflow, dead gutter, chrome eating content | Full width / contain / 3-pane if wide enough |
| RC5 | Builder language | IDs, env vars, rule codes in the first sentence | Plain English primary; jargon secondary |
| RC6 | Performed completeness | Demo buttons, 100% bars, pretty empty graphs | Honest empty / honest % / no mocks |
| RC7 | No contract → regression | Same break “5th time”; screenshot-blocking overflow | Spec + Playwright + screenshot pack |
| RC8 | Family drift | Each Studio looks like a different product | Same shell / KS tokens / design contract |
| RC9 | Scale of taste | Same defects on the next repo | Auditor rule / PDCA leaf / workcell |

## Recurring seven defects (cross-product)

Cognitive load · progressive disclosure · jargon · primary CTA · wide-layout waste · honest state · “looks like an internal tool.”

Apps change (Lenses, A11y Studio, Certificator, Situ8, Capablio, Fleet handbook, Cockpit, Intelligence, Universe, Market). **Defect class does not.**

## Evolution

| Period | Dominant UX ask |
|---|---|
| Late Mar | Public sites + KS + Lenses tiles/nav |
| Early Apr | Situ8/Cynefin mode split and mobile scanability |
| Late Apr–early May | Certificator tables; A11y whole-app IA |
| Mid May | Website UX auditor + parallel handbook remediations |
| Jun–Jul | Cockpit / KA / Capablio; Studio UX PDCA on several Studios |
| Aug | Market ecosystem as research workspace; split UX analyze vs implement workcells |

## Product snapshot (examples only)

| Application | Keep asking | Dominant RCs |
|---|---|---|
| Lenses Studio | Shell, nav, Work vs docs, LLM setup | RC1, RC3, RC5, RC8 |
| A11y Studio | Cockpit, empty states, tokens, overflow | RC2, RC4, RC5, RC7 |
| Certificator | Banks table vs tiles, bulk actions | RC2, RC4, RC6 |
| Situ8 / Cynefin | Simple vs casework; equal-weight start | RC1, RC2, RC5 |
| Capablio | Hub vs chat-first; KS unused | RC3, RC8 |
| Cockpit / KA | Decision dashboards; settings without flags | RC1, RC8 |
| Handbooks / KS | Not a docs shell; width; auditor rules | RC4, RC8, RC9 |
| Forge Market | Ingest off home; honest gauges; ecosystem as research workspace | RC1, RC3, RC6, RC9 |

## Concrete recent asks (quote as examples, not as product requirements)

- Complex pipeline UI: “integrate buttons on specific stages, remove demo buttons, make sure % is correct, because as of now it looks like nothing was ingested”; reference a calmer dashboard gauge language.
- Market: “remove mock things… move all ingest features into separate feature, do not overwhelm main features with data ingestion/processing.”
- Ecosystem map: nine flat “hierarchy” buttons at 1440px will not scale; replace with Scope / Lens / Time / View; three-pane analytical workspace; honest coverage; edge semantics.

## Implied guideline thesis (must appear on a slide)

Highest-leverage rules, measured by repeat rate:

1. Default surface = **job**. Advanced = **machinery**.
2. **One primary action** per state.
3. **Honest emptiness and honest percentages.**
4. Layout for a **wide workbench**, not a marketing column.
5. A **screenshot + hash/contract** so the fifth regression is a test failure.

# KS control catalog (closed list)

Use **these hashes**. Do not invent new three-letter codes.

## Shell / nav

| Hash | Control | Use for | Do not use for |
|---|---|---|---|
| San | Studio app nav / rail | Persistent destination; one active item | Page-local facets |
| Svc | Segmented control | 2–4 immediate modes / lenses | Linear wizard; business lifecycle |
| Wlc | WorkspaceLensControl | Analyst vs operator / simple vs advanced lens | Hiding permission failures |
| Cap | Command palette | Expert global commands | Primary beginner CTA |
| Sab | Sticky action bar | Contextual bulk actions **after** selection; show count | Always-visible nine-button toolbar |
| Ftb | Filter toolbar | Full search/filter workbench | Two-mode toggle (use Svc) |

## Progress / time

| Hash | Control | Use for | Do not use for |
|---|---|---|---|
| Swz | Stepper wizard | User-driven linear steps | Record lifecycle the user does not control |
| Fwb | Workflow stage bar | Business lifecycle of a record | Clickable wizard; ingest “% complete” theater |
| Fen | Event timeline | Historical / audit sequence | Current operational status (use Fsb) |
| Fop | Operation progress | Long-running job with honest stages | Decorative gauges with fake 100% |
| Ffi | Freshness indicator | Stale vs fresh + refresh | Permission ACL |

## Action / decision

| Hash | Control | Use for | Do not use for |
|---|---|---|---|
| Fda | Decision action bar | Approve / reject / verify / governed commit | Navigation or filters |
| Frh | Run header | Job/run identity + outcome lead | Dumping API names as H1 |
| Fut | Undo toast | Transient undo after safe commit | Permanent status |
| Fcg | Confirmation guard | Destructive / irreversible | Every secondary click |

## Feedback / trust

| Hash | Control | Use for | Do not use for |
|---|---|---|---|
| Fsb | Status banner | Page-level operational condition | Long instructional copy |
| Fes | Error summary | Multi-field form errors | Single inline field error (use inline) |
| Fdg | Diagnostic panel | Technical/raw evidence behind disclosure | Primary empty state |
| Fkg | Key-value grid | Inspector metadata | Primary reading path paragraphs |
| Far | Access reason | Why this is read-only / denied | Badge-as-ACL |
| Frg | Read-only field group | Authorization-locked fields | User preference density |
| Fal / Fpv / Fci / Fra | AI label, provenance, confidence, revert | Reviewable AI overlay | Silent auto-replace |

## Data / workbench

| Hash | Control | Use for | Do not use for |
|---|---|---|---|
| Dtb | Data table | Sortable paginated operational lists | Gallery of equal tiles when the job is compare/select |
| Feg | Editable grid adapter | Spreadsheet editing with tokens/keyboard | Informal editable `Dtb` cells |
| Foi | Object inspector | Desktop side inspection | Bottom sheet on wide desktop |
| Fqw | Queue workbench composition | Saved views + columns + bulk + inspector | Marketing card grid |
| Frw | Record workspace composition | Header + metadata + stage + timeline + split | Isolated form with no job context |
| Fix | Inspection workspace | Evidence beside the record | Navigate-away for every inspect |
| Faw | Adaptive workspace | Beginner disclosure + expert palette | Two unrelated apps in one scroll |
| Fao | Async operation composition | Honest job progress + receipt | Demo “ingested 100%” |
| Fwm | Workflow metrics | Blocked / trend / distribution → drill to Dtb | Vanity count tiles with no next action |
| Fai | AI suggestion review | Suggestion as overlay with Fda | Mixing MCP/raw JSON on the analyst map |
| Fjc | Job center | Operator job list | Analyst home |

## Disclosure / persistence

| Hash | Control | Use for | Do not use for |
|---|---|---|---|
| Fch | Context help | In-place plain-language help | Replacing H1 |
| Fsm | Saved view manager | User table preferences | Role authorization |
| Fas / Fdr / Fri | Autosave, draft recovery, recent items | Resume work | Forcing re-entry of filters |
| Ftp / Fsd | Template picker / smart default | Beginner start without equal-weight choices | Showing all templates as peer CTAs |

## Charts (from KS data-charts, not new hashes)

When the **question** is intensity → heatmap; comparison → bar; trend → line/area; KPI vs target → KPI + sparkline; drill → linked `Dtb`. Do not force a node-link graph for matrix questions.

# First-viewport budgets (must appear as a diagram slide)

| Signal | Budget |
|---|---|
| Primary jobs visible without scroll | **1** (one table, one chart stack, or one builder) |
| Visible H2 without tablist | ≤2 warn; >4 fail `DET.STUDIO.JOB_BUDGET` |
| Horizontal action buttons per row | ≤3 `DET.BUTTON.GROUP.MAX` |
| Primary filled CTAs | ≤1 `DET.APP.PRIMARY_CTA` |
| H1 vs active rail | Match after normalization `DET.STUDIO.TITLE_NAV_MATCH` (issuer sub-routes may keep parent rail) |

Copy order on every workspace: **Outcome → Scope → Mechanism (disclosure) → Next action → Trust boundary.** Fail `DET.STUDIO.MECHANISM_LEAD` if the lead opens with harvest/API/pipeline language.

# Required PPTX structure

**Title:** `Forge KS — UX findings to primitives`  
**Subtitle:** `Guideline deltas + refactoring patterns · input artifact · Aug 2026`  
**Footer on every slide:** `KS hashes are canonical · ks.forgesdlc.com/cases/showcase · not a product-specific profile`

Target **32–40 slides**. No filler. If you must cut, cut product anecdotes, not before/after pairs.

## Part A — Briefing (slides 1–7)

1. Title + how this deck is used (guideline input / Cursor PDCA input / KS hash legend).
2. Method + corpus caveats (lower bounds).
3. Headline insight (engineering console vs operator product).
4. Volume table (visual bars, not tiny 8pt table only).
5. Evolution timeline (Mar→Aug) as a single swimlane.
6. Category mix (C1–C10) as a labeled bar/area — shares are ranges.
7. Root-cause matrix (RC1–RC9) with “typical ask” in one line each.

## Part B — KS language (slides 8–13)

8. Studio shell anatomy: rail `San` · header `Frh` · mode `Svc`/`Wlc` · `main` · action row · `Sab` on select. Draw it.
9. First-viewport budget poster.
10. Control-selection maps (six small posters): Choice / Progress / Action / Feedback / Data / Disclosure — copied from the enterprise standard, drawn as mini examples from live KS.
11. Compositions vs primitives: `Fqw Frw Fix Faw Fao Fwm Fai` as assemblies of child hashes.
12. Badge vs banner vs callout vs diagnostic (ENT.APP.03) — four columns, one example each.
13. Deprecate ledger (from the standard): badge≠ACL, no informal editable Dtb, Fwb≠wizard, no bottom-sheet inspector on desktop.

## Part C — Refactoring patterns (slides 14–30)

**Each pattern is exactly two slides: BEFORE (anti-pattern) then AFTER (KS target).**  
BEFORE: grey/red, labeled with C# and RC#.  
AFTER: amber rule, hashes on every control, ENT.APP + DET IDs, one-line guideline delta.

Required pairs (do all):

| Pair | Before (generic, not branded) | After (KS) | Guideline delta to propose |
|---|---|---|---|
| P1 Console leak | Home scroll: ingest form + MCP JSON + mock banner + primary job table | `Wlc` or `Svc` modes; ingest route or Advanced; `Fdg` behind disclosure; `Fjc` for jobs | ENT.APP.07: default lens = job; machinery is a mode, not a peer section |
| P2 Equal-weight CTAs | Nine filled buttons on a row at 1440px | ≤1 primary `.btn-forge`; ≤3 visible; rest in overflow; `Sab` after select | Strengthen `DET.BUTTON.GROUP.MAX` with a **1440px crowding** example in the standard |
| P3 Wrong hierarchy | Flat “H00–H08” as drill levels | Independent axes: Scope / Lens / Time / View as `Svc` or comboboxes + breadcrumbs | New page-type: **multi-axis analytical workspace** (not a wizard, not a lifecycle bar) |
| P4 Tiles vs table | Equal tiles for a comparable record list | `Dtb` + `Ftb` + selection → `Sab` + `Foi` (`Fqw`) | ENT.APP.05: if the job is scan/compare/bulk, table beats tile gallery |
| P5 Narrow workbench | Marketing-width column, below-fold jobs, overflow | Full-height `main`; `ks-split-pane`; `Fix`/`Frw`; no competing H2 | ENT.APP.01 + `DET.STUDIO.JOB_BUDGET`: desktop ≥ split threshold uses panes, not stacked jobs |
| P6 Builder copy | Empty state: “Set portfolioClientId…” | Outcome empty state + one CTA; IDs in `Fdg` | `DET.STUDIO.MECHANISM_LEAD` examples for empty/error, not only page lead |
| P7 Honest progress | Decorative 100% gauge, demo buttons, mocks | `Fao`/`Fop` with real stages; `Ffi`; `DET.APP.DEMO_DISCLOSURE`; no demo on default lens | New/clarify: **performed completeness** is a major (`AI.CREDIBILITY.NO_OVERCLAIM` + `DET.APP.DATA_REFRESH_STALENESS`) |
| P8 Decision dashboard | Six vanity metric cards, no next action | `Fwm` + “blocked / needs review / next”; drill to `Dtb` | ENT.APP.10: every tile must answer a workflow question or be removed |
| P9 Graph vs matrix | Node-link used for “who is most exposed” | Heatmap/matrix for intensity; network only for “what connects” | Add visualization-question table to the standard (already in ENT.APP.10 — **promote to a drawn poster** and extend with graph vs matrix) |
| P10 Screenshot lock-in | Unspecified visual; breaks again | Hash on visual root; full-page capture `DET.STUDIO.FULLPAGE_SHOT`; screenshot pack as acceptance | RC7: design contract + hash is not optional for Studio remounts |

On AFTER slides, include a tiny **“Cursor PDCA suggestion shape”** footer:

`implementation_phase: layout|controls|polish` · `suggested_ks_component: <hash>` · `rule_id: <DET.*>` · `do: 1–4 bullets`

## Part D — Guideline adjustment backlog (slides 31–36)

This is the **actionable input** for KS maintainers. Each item: **proposed edit location** (standard section), **add vs demote**, **acceptance evidence**.

Must include:

1. Add **performed completeness** (RC6) as an explicit anti-pattern under ENT.APP.03 / AI credibility — demo, mock, and non-honest % on the default lens.
2. Add **page-type: ingest/processing** as a **separate workspace** from the analyst/operator job (RC1) — not a peer H2.
3. Add **page-type: multi-axis analytical workspace** (Scope/Lens/Time/View) so `Fwb`/`Swz` are not misused as graph “levels” (RC3).
4. Promote **table-vs-tile rule** for comparable records (RC2/RC4) under ENT.APP.05.
5. Empty/error copy must pass `DET.STUDIO.MECHANISM_LEAD` (RC5).
6. Desktop inspector: restate demote bottom sheet; require `Foi` / split pane above a width threshold (RC4).
7. Visualization-question table: network vs flow vs matrix vs map vs timeline vs table (RC9) — one poster + proposed standard subsection.
8. Screenshot + `data-ks-hash` as **remount acceptance**, not a nice-to-have (RC7).
9. **Do not** add a Fleet-named profile. Keep rules product-agnostic.
10. Rank the eight deltas **P0 / P1 / P2** by how often the Cursor corpus repeats them (P0 = RC1, RC2, RC6, RC4).

## Part E — Close (slides 37–end)

- One-page “KS control cheat sheet” (all hashes in this catalog, one line each).
- How to use this PPTX in Cursor: extract P0 deltas → edit `forge-enterprise-app-ux-standard.md` + ENT.APP YAML examples → add one showcase composition if `GAP`; do not invent hashes.
- Sources + caveats slide.

# Python-pptx implementation notes

- Widescreen 13.333" × 7.5".
- Master: dark background, footer, no default light theme.
- Build **reusable shape helpers**: `hash_chip()`, `ks_card()`, `before_label()`, `after_label()`, `shell_frame()`.
- Body text ≥ 14 pt. Captions ≥ 11 pt. Do not put 8 pt paragraphs.
- Max 6 bullets per text slide. Prefer drawn anatomy over bullets.
- File name: `forge-ks-ux-findings-to-primitives-2026-08.pptx`

# Self-check before delivering the file

- [ ] Every AFTER control has a real hash from the catalog
- [ ] No `/showcase/` URL missing `/cases/`
- [ ] No Mermaid, emoji, stock people, glassmorphism
- [ ] P1–P10 before/after pairs present
- [ ] Guideline backlog has P0/P1/P2 ranks
- [ ] Corpus numbers labeled lower bound
- [ ] Studio vs marketing rule distinction stated
- [ ] Downloadable pptx attached

If python-pptx hits a complexity wall, **reduce decoration, not pairs**. Never skip P7 (honest state) or P1 (console leak).

END GPT PROMPT
````

## After you have the PPTX

Use it as input, not as a merge:

1. Walk Part D against `docs/design/forge-enterprise-app-ux-standard.md` and `docs/design/enterprise-app/rules/ENT.APP.*.yaml`.
2. Any `GAP` control stays a guideline note until a KS primitive ships in kitchensink first (not only in a consumer).
3. Refactoring pairs P1–P10 are the preferred few-shots for Studio UX PDCA `suggested_ks_component`.
