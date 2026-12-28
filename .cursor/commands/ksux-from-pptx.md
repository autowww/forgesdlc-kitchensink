Convert the PPTX or KSUX path named in the user's invocation into governed, implementation-ready UX and implement only the requested targets.

Follow `docs/design/pptx-ux-bridge/README.md` and all applicable KSUX project rules.

Process:

1. Resolve the input path, requested mode (`create`, `update`, or `refactor`), and target (`web`, `electron`, `mobile-web`, `native-mobile`, or `all`). Infer missing values from the repository and request without blocking progress.
2. Locate the current KS `docs/design/catalog/visual-registry.generated.json` if present.
3. Run `tools/pptx-ux-bridge/harness/bin/ksux-workflow.mjs` into `tools/pptx-ux-bridge/.work/<deck-stem>/`.
4. Read the semantic model and generated target plans. Surface any low-confidence or unresolved choices before relying on them.
5. Inspect the existing implementation and choose shipped whole-job compositions before lower-level primitives.
6. Implement the requested target(s), preserving target boundaries and required states.
7. Run audits, build/tests, and accessibility checks.
8. Write or update `tools/pptx-ux-bridge/.work/<deck-stem>/traceability.md`.
9. Report changed files, resolved KS choices, target adaptations, verification results, and remaining decisions.

Do not reproduce slide coordinates as absolute application layout unless the slide explicitly represents a fixed presentation/storytelling surface.
