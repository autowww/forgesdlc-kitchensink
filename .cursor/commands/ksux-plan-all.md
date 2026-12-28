Generate a complete, plan-only KSUX package from the PPTX or KSUX file named in the user's invocation.

Do not modify application implementation files.

1. Locate the current KS registry at `docs/design/catalog/visual-registry.generated.json` if available.
2. Run `tools/pptx-ux-bridge/harness/bin/ksux-workflow.mjs` for `web,electron,mobile-web,native-mobile` into `tools/pptx-ux-bridge/.work/<deck-stem>/`.
3. Validate and audit every generated plan.
4. Create `tools/pptx-ux-bridge/.work/<deck-stem>/traceability.md` with source slide/shape, semantic role, selected KS component/hash, target adaptation, and unresolved decisions.
5. Summarize the recommended composition/shell/primitives per target and call out any plan that requires a governed adapter or native substitution.
