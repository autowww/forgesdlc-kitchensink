# Create/update UX from PPTX — prompt template

Paste the reusable preamble first, then fill this template.

```text
TASK MODE: <create | update | refactor>
SOURCE PPTX: <path, attachment, or slide images>
SOURCE KSUX SIDECAR: <path or none>
TARGETS: <web | electron | mobile-web | native-mobile>
PRODUCT MODE: <operator-app | marketing | docs | analytics | presentation>
CURRENT CODEBASE: <repo/path/framework>
CURRENT KS REGISTRY: <path/revision>
ALLOWED CHANGE SCOPE: <files/routes/components>
MUST-PRESERVE BEHAVIOR: <routes, API contracts, analytics, permissions>

Required workflow:
1. Inventory all slides and classify each as implementation-bearing, state variant, responsive variant, or narrative-only.
2. Build/update the KSUX semantic model before choosing components.
3. Resolve current active KS hashes/names and select whole-job compositions first.
4. Produce one target plan per requested target, including substitutions and responsive transformations.
5. Implement or patch the code with stable source-to-code traceability markers/comments where appropriate.
6. Run deterministic bridge checks, KS UX rules, accessibility checks, and target interaction tests.
7. Report:
   - screen inventory;
   - KS component selection matrix with rationale;
   - target divergence matrix;
   - implementation changes;
   - state and accessibility coverage;
   - audit findings fixed/remaining;
   - unresolved decisions and confidence.

Do not:
- convert slide coordinates directly into absolute-positioned UI;
- infer missing data/APIs as real;
- use a badge as an ACL or serious failure explanation;
- make createDataTable editable ad hoc;
- use a workflow stage bar as a user-driven wizard;
- use a bottom sheet as a desktop Electron inspector;
- claim web KS components are native mobile components.
```
