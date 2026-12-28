# UX interface spokes

Maintainer dual wiki for whole-application interface descriptions. Slide decks stay in the [PPTX UX bridge](../pptx-ux-bridge/README.md). This folder describes an application shell that is read on three spokes: web, desktop, and mobile.

| Wiki | File | Covers |
|------|------|--------|
| Wiki A — authoring | [01-authoring.md](01-authoring.md) | How to write a `ks.interface/1` file, including as-is, to-be, and the light and dark palettes |
| Wiki B — spoke translation | [02-spokes.md](02-spokes.md) | How the three spokes and the shared theme map onto existing KS targets, and the Lenses first consumer |

Machine contract: [tools/ux-interface/schema/interface.schema.json](../../../tools/ux-interface/schema/interface.schema.json).

Checker, from the Kitchen Sink repo root:

```bash
node tools/ux-interface/bin/check-interface.mjs --as-is <as-is.json> --to-be <to-be.json>
node tools/ux-interface/bin/check-interface.mjs --self-test
```

Product descriptions live in the product repo. Lenses is the first consumer: `forge-lenses/docs/design/ux-interface/`. The public handbook page is the showcase hub `ux-interface.html` (hash `Uxi`) at `https://ks.forgesdlc.com/cases/showcase/ux-interface.html`.

These files describe an interface. They do not render one, and they do not replace a product's feature flags.
