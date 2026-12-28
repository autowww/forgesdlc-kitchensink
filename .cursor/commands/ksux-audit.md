Audit the PPTX-derived UX artifacts or implementation named by the user without making code changes unless explicitly requested.

1. Validate the KSUX semantic model with `tools/pptx-ux-bridge/harness/bin/ksux.mjs validate`.
2. Regenerate target plans against `docs/design/catalog/visual-registry.generated.json` when the existing plan is stale or unverified.
3. Run bridge audit for every relevant target via `tools/pptx-ux-bridge/harness/bin/ksux.mjs audit`.
4. Inspect implementation coverage for required states, permissions, action consequences, accessibility, responsive transformation, Electron security boundaries, and native substitutions.
5. Produce findings ordered by severity with source slide/shape, affected implementation file, selected KS contract/hash, evidence, and recommended remediation.
