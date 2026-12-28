# KS PPTX–UX Bridge — PDCA prompt pack

Composer **2.5** only (never `composer-2.5-fast`). One leaf per turn.

## How to run

1. Read [ORDER.txt](ORDER.txt) top to bottom.
2. Open the first leaf whose **Check** is not green: `<ID>.md`.
3. Paste the full leaf into a Composer 2.5 agent (or use `.cursor/rules/ks-pptx-ux-pdca.mdc`).
4. Run the leaf **Check** commands; commit on `feature/pptx-ux-bridge` when green.
5. If Check fails, re-run the same leaf with failure output (**Adjust**).

Master sequence: [00-master-sequence.md](00-master-sequence.md).

Tool path: `tools/pptx-ux-bridge/`. Default registry: `docs/design/catalog/visual-registry.generated.json`.
