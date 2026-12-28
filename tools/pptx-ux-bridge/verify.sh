#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO=$(CDPATH= cd -- "$ROOT/../.." && pwd)
cd "$ROOT"

if [ -x "$REPO/.venv/bin/python3" ]; then
  export PYTHON="$REPO/.venv/bin/python3"
fi
PYTHON_BIN=${PYTHON:-python3}

node -e 'const fs=require("fs"); for (const f of ["schema/ksux.schema.json","schema/ksux-plan.schema.json","catalog/ks-component-map.json","examples/queue-workbench.ksux.json","harness/package.json","harness/test/fixtures/registry.json"]) JSON.parse(fs.readFileSync(f,"utf8"));'
node --check harness/bin/ksux.mjs
node --check harness/src/core.mjs
node --check harness/src/pptx.mjs
python3 -c 'compile(open("harness/python/inspect_pptx.py", encoding="utf-8").read(), "harness/python/inspect_pptx.py", "exec")'
node harness/bin/ksux.mjs validate examples/queue-workbench.ksux.json
(
  cd harness
  npm test
)

if "$PYTHON_BIN" -c 'import pptx' 2>/dev/null; then
  "$PYTHON_BIN" -m pytest -q harness/python/test_pptx_primitives.py harness/python/test_pptx_layouts.py harness/python/test_pptx_screenshots.py harness/python/test_pptx_trace.py harness/python/test_roundtrip.py harness/python/test_interface_reader.py harness/python/test_fqw_golden.py
  TMPGEN=${TMPDIR:-/tmp}/ksux-gen-$$.pptx
  node harness/bin/ksux.mjs generate examples/queue-workbench.ksux.json --out "$TMPGEN"
  test -f "$TMPGEN"
  rm -f "$TMPGEN"
  TMPFQW=${TMPDIR:-/tmp}/Fqw-$$ 
  node harness/bin/ksux.mjs from-interface --hash Fqw --out "$TMPFQW.ksux.json" --pptx "$TMPFQW.pptx"
  test -f "$TMPFQW.pptx"
  rm -f "$TMPFQW.ksux.json" "$TMPFQW.pptx"
else
  echo "skip: python-pptx not installed (pip install -r harness/python/requirements-pptx.txt)" >&2
fi

node check-ks-component-map.mjs --repo "$REPO" --registry "$REPO/docs/design/catalog/visual-registry.generated.json"

TMP=${TMPDIR:-/tmp}/ksux-verify-$$
mkdir -p "$TMP"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM

for target in web electron mobile-web native-mobile; do
  node harness/bin/ksux.mjs plan examples/queue-workbench.ksux.json --target "$target" --out "$TMP/$target.plan.json"
  node harness/bin/ksux.mjs audit "$TMP/$target.plan.json"
done

printf '%s\n' 'KS PPTX UX Bridge verification passed.'
