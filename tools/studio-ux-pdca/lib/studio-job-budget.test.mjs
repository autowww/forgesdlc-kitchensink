#!/usr/bin/env node
import assert from "node:assert/strict";
import test from "node:test";
import { evaluateJobBudgetFindings } from "./studio-job-budget.mjs";

test("JOB_BUDGET peer regions major without tabs", () => {
  const findings = evaluateJobBudgetFindings({
    h2Count: 1,
    hasTablist: false,
    visiblePeerJobRegions: 2,
  });
  assert.equal(findings.length, 1);
  assert.equal(findings[0].severity, "major");
});

test("JOB_BUDGET single table + inspector region count 1 passes peer check", () => {
  const findings = evaluateJobBudgetFindings({
    h2Count: 1,
    hasTablist: false,
    visiblePeerJobRegions: 1,
  });
  assert.equal(findings.filter((f) => f.severity === "major").length, 0);
});

test("JOB_BUDGET h2 warn still applies", () => {
  const findings = evaluateJobBudgetFindings({
    h2Count: 3,
    hasTablist: false,
    visiblePeerJobRegions: 0,
  });
  assert.ok(findings.some((f) => f.severity === "warn"));
});
