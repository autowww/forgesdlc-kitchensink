# Consumer visual registry template

Product repos (Forge Market Studio, Fleet handbook sites, etc.) may maintain a **consumer-only** visual registry beside the Kitchen Sink canonical catalog. Consumer rows cover surfaces that emit `hash` / `data-ks-hash` markers in the product UI but are not part of the KS showcase build.

## File location

Place `docs/design/visual-registry.yaml` at the consumer repo root (for example `forge-market/docs/design/visual-registry.yaml`). Paths in `source_paths` are relative to that repo.

## Row shape (minimal)

```yaml
entries:
  - hash: Cap
    type: chrome-region
    name: Account cap shell
    slug: account-cap
    status: active
    emits_html: true
    source_paths:
      - studio-ui/src/pages/AccountShell.tsx
    root_selector: .fm-account-cap
    notes: Reuses KS Cap chrome-region hash; registered in consumer registry for hash audit.
```

## Required marker contract

Every emitted visual root should include **both**:

- `hash="XYZ"` (when applicable in static HTML)
- `data-ks-hash="XYZ"`

Use three ASCII letters; letters should be distinct unless `hash_exception_reason` is documented in the registry.

## Validation

From the Kitchen Sink repo (or with `node` on PATH):

```bash
node tools/design-catalog/check-consumer-hashes.mjs \
  --dir /path/to/consumer/studio-ui/dist \
  --registry docs/design/catalog/visual-registry.generated.json \
  --consumer-registry /path/to/forge-market/docs/design/visual-registry.yaml \
  --strict
```

`--consumer-registry` merges consumer rows with the KS generated registry so product-only hashes (Account subnav, KPI cards, etc.) are recognized during CI or pre-deploy audits.

## When to add a row

| Signal | Action |
|--------|--------|
| New Account (or product) component with `data-ks-hash` | Add row + source path |
| Reused KS hash (Cap, Svc, San) | Optional consumer row for traceability |
| Family-covered primitive | Note parent hash in `notes`; omit duplicate contract |

Do not duplicate the full KS catalog in consumer YAML — only product-specific or explicitly traced reuse rows.
