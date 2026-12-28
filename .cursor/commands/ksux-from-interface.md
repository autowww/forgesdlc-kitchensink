Generate a KSUX semantic model and optional target plans from an existing KS interface hash (registry + contract + ENT.APP).

```bash
node tools/pptx-ux-bridge/harness/bin/ksux.mjs from-interface \
  --hash Fqw \
  --out tools/pptx-ux-bridge/.work/Fqw/Fqw.ksux.json \
  --pptx tools/pptx-ux-bridge/.work/Fqw/Fqw.pptx
```

Then validate and plan:

```bash
node tools/pptx-ux-bridge/harness/bin/ksux.mjs validate tools/pptx-ux-bridge/.work/Fqw/Fqw.ksux.json
node tools/pptx-ux-bridge/harness/bin/ksux.mjs plan tools/pptx-ux-bridge/.work/Fqw/Fqw.ksux.json --target web
```

Commit seeds under `docs/design/pptx-ux-bridge/interfaces/` when stable. See Wiki A/B in `docs/design/pptx-ux-bridge/`.
