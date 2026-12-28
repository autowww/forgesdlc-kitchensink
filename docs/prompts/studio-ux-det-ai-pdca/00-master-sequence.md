# Studio UX DET + AI rules — master sequence

**Goal:** Close the gap between repeatable operator defects (peer jobs, fake progress, wrong control type) and what DET measures; teach GPT assess to judge residual AI only; wire auditor, scorer, and implementer to the same closed pack.

**Repo:** `forgesdlc-kitchensink` only. Branch: `feature/studio-ux-det-ai-rules`.

**Closed pack:** `tools/studio-ux-pdca/lib/enterprise-app-ruleset.json`

**GPT assess:** `tools/studio-ux-pdca/prompts/assess-studio-ux.txt` + includes + examples

## Authority

- **DET** — deterministic DOM/capture checks (`DET.STUDIO.*`, `DET.APP.*`). Auditor and scorers consume findings; separate CLIs.
- **AI** — judgment principles in the closed pack. GPT assess and (for `--app`) website AI batches cite them. Platinum scores AI only when confidence ≥ 0.65 and `deterministicCoverage` is not `covered`.
- **Implementer** — runs ranked `do[]` and DET Check; does not re-run ChatGPT assess.

## Forbidden (all leaves)

- No Mermaid fences
- No Fleet-named auditor profile
- No `analyze-website-ux.mjs` importing `score-website-ux.mjs` or the reverse
- No consumer `studio-ui` remounts (implementer later)
- No new KS visual hashes
- No ChatGPT on the implement worker
- No bundling the next leaf in the same turn
- Cursor rules: `alwaysApply: false` only

## ORDER

See [ORDER.txt](ORDER.txt). Campaign complete when **E04** Check is green.

**Sequence:** C wave (AI pack rows) completes before D wave (GPT prompt sections) so few-shots cite pack `rule_id`s that exist.

## Phase map

| Wave | Leaves | Deliverable |
|------|--------|-------------|
| A | A00–A01 | PDCA pack + Cursor runner |
| B | B01–B06 | DET R01–R06 (extend or new checks) |
| C | C01–C07 | AI pack R07–R13 (adopt + new principles) |
| D | D01–D09 | GPT sections G1–G9 in assess prompt + includes + examples |
| E | E01–E04 | Website app AI contract, implementer check[], layout-phase KS, drift gate |
