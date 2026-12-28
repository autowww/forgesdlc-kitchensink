# AI.APP.HONEST_PROGRESS

Default lens must not perform “done”: fake percentages, mock completeness bars, or green success chrome while the workspace is empty, idle, or awaiting input.

Use when **`DET.APP.PROGRESS_BOUND_TO_JOB`** does not fire (CSS-only bars, copy says “complete” without `[role=progressbar]`, decorative gauges). Pair with **`Fao`** remediation; set `candidateDeterministicRule` to `DET.APP.PROGRESS_BOUND_TO_JOB` when the pattern is repeatable.

Return findings with required metadata: principleId, severity, deterministicCoverage, candidateDeterministicRule, screenshotOrDomEvidence, hashesOrContractsAffected, confidence, recommendedFixScope, sourceFilesLikelyAffected.
