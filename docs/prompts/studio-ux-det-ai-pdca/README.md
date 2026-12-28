# Studio UX DET + AI rules — PDCA prompt pack

Composer **2.5** only (never `composer-2.5-fast`). One leaf per turn.

## How to run

1. Branch: `feature/studio-ux-det-ai-rules`.
2. Read [ORDER.txt](ORDER.txt) top to bottom.
3. Open the first leaf whose **Check** is not green: `<ID>.md`.
4. Paste the full leaf into a Composer 2.5 agent (or use `.cursor/rules/studio-ux-det-ai-pdca.mdc`).
5. Run the leaf **Check** commands; commit when green.
6. If Check fails, re-run the same leaf with failure output (**Adjust**).

Master sequence: [00-master-sequence.md](00-master-sequence.md).

Pack path: `docs/prompts/studio-ux-det-ai-pdca/`.

Closed pack: `tools/studio-ux-pdca/lib/enterprise-app-ruleset.json`.
