Verify the installed KS PPTX UX Bridge and report whether the workspace is ready for Composer-driven PPTX UX work.

Run:

```bash
cd tools/pptx-ux-bridge
./verify.sh
```

Then confirm that `.cursor/rules/00-ksux-activation.mdc`, the other KSUX rules, the KSUX commands, schemas, catalog, examples, maintainer wikis under `docs/design/pptx-ux-bridge/`, and workflow CLI exist. Do not run `npm install` unless the user requests the optional all-Node PPTX parser; the Python fallback can inspect PPTX files without those Node dependencies.
