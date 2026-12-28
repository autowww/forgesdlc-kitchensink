# AI-enabled design principles (`AI.*`)

These principles require **human-style judgment**—holistic reading of screenshots, copy nuance, perceived hierarchy, and credibility. They complement **`DET.*`** rules; they **do not** replace hash governance or catalog checks.

AI review is an **advisory layer**: it surfaces high-order design quality, proposes **candidate deterministic rules** for repeatable patterns, and records how much of the issue is already covered by existing checks.

## Required finding shape (every AI finding)

Each finding MUST include the judgment metadata below (in addition to `url`, `severity`, `title`, and other batch-schema fields your runner specifies).

```json
{
  "principleId": "AI.CONTEXT.COGNITIVE_CLARITY",
  "deterministicCoverage": "covered|partially-covered|not-covered",
  "candidateDeterministicRule": "...",
  "hashesOrContractsAffected": ["..."],
  "screenshotOrDomEvidence": "...",
  "confidence": 0.0,
  "recommendedFixScope": "copy",
  "sourceFilesLikelyAffected": ["content/index.md"]
}
```

| Field | Meaning |
|--------|--------|
| `principleId` | One of the **canonical** `AI.*` ids in the next section (primary judgment lens). |
| `deterministicCoverage` | Whether an existing deterministic check already catches this pattern: `covered`, `partially-covered`, or `not-covered`. |
| `candidateDeterministicRule` | If the issue is repeatable, propose a concrete **`DET.*`** id and check shape; otherwise explain why it must stay AI-only. |
| `hashesOrContractsAffected` | Relevant `hash="XYZ"` / contract paths / registry ids. |
| `screenshotOrDomEvidence` | What you saw (DOM snippet, screenshot path, or observable on-page signal). |
| `confidence` | Model confidence in **this** finding, **0.0–1.0** (not severity). |
| `recommendedFixScope` | Suggested change surface: `copy`, `layout`, `component`, `generator`, `contract`, `theme`, or `multi`. |
| `sourceFilesLikelyAffected` | Repo-relative paths most likely to change (may mirror `sourceFiles`). |

**Promotion bias:** Prefer turning repeatable issues into **`DET.*`** (or catalog) checks. Record promotion intent in `candidateDeterministicRule` on any finding; do not use a separate scored `principleId` for discovery-only vocabulary (see **Legacy and discovery-only ids**).

## Canonical AI review principles (required `principleId` set)

These ids are the **primary** judgment lenses for AI batches. They match the **explicit-only** registry selection from matrix/taxonomy (`tools/website-ux-auditor/design-rules/registry.generated.json`). Extended principles later in this doc are optional vocabulary; align new work to these six where possible.

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.PREMIUM.ENTERPRISE_FEEL` | Does this feel deliberate, calm, and confident—not hectic or “template soup”? | Spacing generosity, typographic refinement, consistent radii, purposeful imagery |
| `AI.VISUAL.HIERARCHY` | Is there a clear focal path where scale, contrast, and grouping make the next read obvious? | Hero → proof → depth; intentional contrast steps; no competing “equal-weight” shouting |
| `AI.CONTEXT.COGNITIVE_CLARITY` | Can a first-time reader form a correct mental model in one pass? | Jargon explained before reuse; progressive disclosure; headings match substance |
| `AI.VISUAL.PRODUCT_EXPLANATORY_VALUE` | Do visuals explain product structure or user benefit—not generic decoration? | Diagrams tied to claims; captions earn their space |
| `AI.CREDIBILITY.NO_OVERCLAIM` | Are capabilities stated in bounded, verifiable ways? | Absence of invented certifications, metrics, or logos; trust copy matches inspectable reality |
| `AI.CONTRACT.IMPLEMENTATION_USEFULNESS` | Could an engineer implement from the contract (or paired specs) without guessing UX intent? | Concrete anatomy, states, edge cases; element-specific acceptance signals |

## Legacy and discovery-only ids

Tooling **normalizes** legacy `principleId` values to the canonical ids above before scoring and gating. These ids may still appear in older prompts or narrative copy but are **not** separate registry AI rules:

| Id | Status | Canonical replacement | Reason |
|----|--------|----------------------|--------|
| `AI.VISUAL.HIERARCHY_CONFIDENCE` | legacy | `AI.VISUAL.HIERARCHY` | Renamed for matrix/taxonomy alignment |
| `AI.GOVERNANCE.CREDIBILITY` | legacy | `AI.CREDIBILITY.NO_OVERCLAIM` | Split into credibility + trust boundary rules in registry |
| `AI.CONTRACT.ACTIONABILITY` | legacy | `AI.CONTRACT.IMPLEMENTATION_USEFULNESS` | Same judgment lens under explicit registry id |
| `AI.CONTRACT.FAMILY_COVERAGE_JUSTIFIED` | discovery-only | — | Extended contract vocabulary; not matrix-selected |
| `AI.RULE_DISCOVERY.CANDIDATE_DETERMINISTIC_RULE` | discovery-only | — | Use `candidateDeterministicRule` metadata instead |

## Premium & credibility (extended)

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.TRUST.BOUNDARY_CLARITY` | Are data, execution, and human-control boundaries understandable without insider knowledge? | Plain-language trust copy; avoids hand-wavy “AI magic” |
| `AI.CREDIBILITY.NO_OVERCLAIM` | Are capabilities stated in bounded, verifiable ways? | Absence of invented certifications, metrics, or logos |

## Context & narrative (extended)

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.NARRATIVE.COHERENCE` | Does the page tell one ordered story (problem → outcome → mechanism → next step)? | Section sequencing; no argumentative contradictions |
| `AI.CONTEXT.BURDEN_SUBJECTIVE` | Despite passing numeric **`DET.CONTEXT.BURDEN`**, does the page still feel overwhelming? | Visual noise, competing focal points, dense diagrams |

## Visual communication (extended)

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.VISUAL.RHYTHM_SUBJECTIVE` | Do spacing and grouping feel rhythmic, not accidental? | Repeated motifs; aligned grids |

## Components & contracts (extended)

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.CONTRACT.IMPLEMENTATION_USEFULNESS` | Could an engineer implement from the contract without guessing UX intent? | Concrete anatomy, states, edge cases |
| `AI.CONTRACT.FAMILY_COVERAGE_JUSTIFIED` | Does family-level wording truly cover every child hash—or should children split? | Child variance vs boilerplate |

## Data & diagrams

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.DATA.INSIGHT_LEGIBILITY` | Does the chart communicate the intended insight—not only accurate geometry? | Annotation, emphasis, takeaway title |
| `AI.DIAGRAM.SEMANTIC_ACCURACY` | Do shapes/arrows match the described mechanism? | Mismatch between caption and topology |

## Motion & ambient

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.MOTION.INTENTIONALITY` | Does motion guide attention—or distract from reading? | Timing, easing, restraint |
| `AI.AMBIENT.READABILITY_CONFLICT` | Do ambient layers reduce text readability or affordance clarity? | Contrast under particles/canvas |

## Desktop / app UX

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.APP.WORKFLOW_CONTINUITY` | Do panels, tabs, and routes preserve sense of place? | Orientation cues; stable chrome |
| `AI.APP.DENSITY_BALANCE` | Is information dense without feeling chaotic (ops/console contexts)? | Grouping, labeling, affordances |
| `AI.APP.WORKFLOW_RISK_GUARDRAILS` | Are destructive or irreversible actions guarded proportionately? | Confirm steps; scope labels; undo where feasible |
| `AI.APP.HONEST_PROGRESS` | Does the default lens avoid performing “done” (fake %, mock completeness, idle green bars)? | Progress copy vs empty/idle workspace; decorative completion without job receipt |
| `AI.APP.CONTROL_TYPE_FIT` | Is the right primitive used for the job (table vs tiles, `Swz` vs `Fwb`, inspector vs second page)? | Record-set gallery where operators need scan/compare; lifecycle bar used as wizard |
| `AI.APP.VIZ_QUESTION_FIT` | Does chart topology match the analytical question (time series vs exposure matrix vs rank table)? | Wrong graph type for stated question; unlabeled node-link where table/heatmap fits |

## Forms, dashboards, and states

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.FORM.FRICTION_AND_RECOVERY` | Can users recover from mistakes without retyping everything? | Inline errors tied to fields; summary + focus; preserved values |
| `AI.DASHBOARD.ACTIONABILITY_PRIORITY` | Do operators see what to do next—not only metrics? | Primary actions above vanity counts; stale vs actionable rows |
| `AI.EMPTY_STATE.USEFULNESS` | Does an empty view explain why and offer a next step? | Cause + permission + CTA; not a bare “No data” |
| `AI.ERROR_COPY.REASSURANCE` | Do errors reassure and state recovery without blame? | Plain language; what happened; what to do next |

## Navigation, onboarding, and responsive comprehension

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.INFORMATION_SCENT.NEXT_STEP` | Is the next action obvious from labels, hierarchy, and placement? | CTA scent matches user goal; no dead-end nav |
| `AI.ONBOARDING.PROGRESSIVE_DISCLOSURE` | Is complexity revealed in stages matched to readiness? | Essentials first; advanced depth linked, not dumped |
| `AI.RESPONSIVE.CROSS_DEVICE_COMPREHENSION` | Does meaning survive mobile/tablet/desktop—not just reflow? | No clipped critical copy; touch targets; readable tables |

## Trust, brand, and data provenance

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.TRUST.DATA_FRESHNESS_PROVENANCE` | Can users judge whether data is current and scoped correctly? | Timestamps; source; refresh affordance; scope labels |
| `AI.BRAND.GENERICITY_AND_DIFFERENTIATION` | Does the product feel intentionally branded—not generic template soup? | Distinct voice, typography rhythm, purposeful imagery |

## React & Python surfaces (judgment layer)

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.APP.PRIMITIVE_CONSISTENCY` | Do primitives feel like one system (states, focus, density)? | Mixed metaphors across controls |
| `AI.PY.HTML_AUTHORING_QUALITY` | Does generated HTML read as intentional markup—not accidental nesting soup? | Heading jumps, redundant wrappers |

## Styles & scripts (judgment layer)

| Principle ID | Review question | Signals looked for |
|----------------|----------------|-------------------|
| `AI.THEME.PERSONALITY_COHERENCE` | Does the theme reinforce brand temperament without fighting content? | Accent usage; dark/light balance |
| `AI.JS.BEHAVIOR_DISCOVERABILITY` | Are interactions hinted or documented where non-obvious? | Hover affordances, helper copy |

---

**Governance:** AI review is **KS-wide**. Do **not** introduce product-specific profiles (including Fleet-specific audit packs); use consumer sites only as generic fixtures when illustrating repeatable patterns.
