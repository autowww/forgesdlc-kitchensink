# KSUX harness

## Commands

```text
inspect <deck.pptx> [--out deck.ksux.json]
validate <deck.ksux.json>
plan <deck.ksux.json> --target <target> [--registry current-registry.json] [--out plan.json]
audit <plan.json>
prompt <deck.ksux.json> --target <target> [--mode create|update|refactor] [--registry ...] [--out prompt.md]
```

### `inspect`

Portable PPTX inspector. It first uses the Node OOXML parser when `fflate`, `fast-xml-parser`, and `yaml` are installed. If those packages are unavailable, the CLI automatically invokes `python/inspect_pptx.py`, which uses standard-library ZIP/XML parsing and optional PyYAML.

It reads:

- slide order and size;
- slide notes `[KSUX]` YAML blocks;
- shape names and Alt Text metadata;
- text, placeholder type, shape type, and normalized bounds;
- charts/tables as graphic-frame types.

It does **not** promise to recover Office JavaScript tag storage. An Office add-in should export PowerPoint tags directly to the sidecar.

For generated decks, stamp Selection Pane identity with PptxGenJS `objectName: "KSUX::<role>::<id>"`; the generic `name` option does not set the PowerPoint object name for text shapes.

### `plan`

Resolves semantic archetypes and roles through `../catalog/ks-component-map.json`. With `--registry`, every hashed choice is verified against the current KS generated registry and enriched with current name/slug/type/status/source symbols.

### `audit`

Runs deterministic bridge checks. It does not replace the KS website UX auditor, Studio UX PDCA, or accessibility auditor.

## Exit codes

- `0`: valid/no error-level findings;
- `1`: validation or audit errors;
- `2`: usage/runtime/dependency failure.

### `ksux-workflow`

Cursor-oriented orchestration command. It accepts either a `.pptx` deck or an existing `.ksux.json` file, validates the semantic model, generates one or more target plans, audits them, creates implementation prompts, and writes `workflow-summary.json`.

```bash
node bin/ksux-workflow.mjs proposal.pptx \
  --out-dir ../../ux/ksux/proposal \
  --targets web,electron,mobile-web,native-mobile \
  --mode update \
  --registry /path/to/visual-registry.generated.json
```


The workflow also writes `traceability.generated.md`, a source-slide/shape → semantic role → KS choice → target-adaptation scaffold. Composer should complete its implementation-file and verification-evidence columns or merge it into the repository's maintained `traceability.md`.
