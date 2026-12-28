# Changelog

## 0.1.0-ks — 2026-08-20

- Integrated the PPTX UX bridge into `forgesdlc-kitchensink` at `tools/pptx-ux-bridge/`.
- Renamed the harness package to `@forge/pptx-ux-bridge`.
- Default workflow output directory is `tools/pptx-ux-bridge/.work/`.

## 1.0.0 — 2026-08-20

- Added dual wiki for semantic PPTX authoring and KS target translation.
- Added KSUX and target-plan JSON Schemas.
- Added machine-readable KS archetype/role/target crosswalk.
- Added Node CLI for PPTX inspect, validate, plan, audit, and prompt generation.
- Added current-registry verification path and explicit Web/Electron/mobile boundaries.
- Added example queue-workbench contract and tests.
- Added native substitution traceability and current-registry verification tests.
- Added a Python OOXML fallback for PPTX inspection and verified it against a generated annotated deck.
- Added KS analysis, generated target examples, and one-command package verification.

## 1.1.0 — Cursor Composer package

- Added `.cursor/rules` and `.cursor/commands` integration through the outer package.
- Added `ksux-workflow.mjs` orchestration for PPTX/KSUX intake, validation, multi-target plans, audits, and prompts.
- Added safe installation, verification, and legacy `.cursorrules` fallback guidance.
