# Reusable KS PPTX UX preamble

Use this block at the beginning of every create/update prompt that uses PPTX media as a UX source.

```text
Treat the PowerPoint as UX intent and review media, not as a pixel-perfect implementation specification. First construct or update a KSUX semantic model for each implementation-bearing slide: stable screen ID, one primary user job, archetype, entities, states, actions/consequences, permissions, data/freshness, responsive invariants, and source slide/shape traceability.

Resolve implementation choices against the current forgesdlc-kitchensink visual-registry.generated.json. Prefer a shipped whole-job KS composition, then a compatible KS layout, then KS primitives/factories, then a governed adapter. Reject deprecated or semantically incorrect component hints. Do not invent one-off controls while an active KS contract fits.

Produce a separate target plan for Web, Electron, mobile web, and native mobile when requested. For Electron, reuse KS tokens/React primitives inside the renderer but keep window chrome, preload/IPC, and app shell in the consumer app. For mobile web, transform navigation, tables, inspectors, filters, and actions rather than shrinking desktop geometry. For native mobile, preserve semantics and audit rules but map to native equivalents; do not claim direct KS DOM reuse.

Preserve one primary job, one primary CTA, required default/loading/empty/error/stale/permission states, accessible names/focus/keyboard or touch behavior, reduced motion, data summaries, and recovery. Emit a traceability matrix from PPTX slide/shape → semantic role → selected KS hash/name → target adaptation → implementation file → audit rules. List low-confidence or unresolved decisions explicitly.
```
