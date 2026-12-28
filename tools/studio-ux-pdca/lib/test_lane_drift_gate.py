#!/usr/bin/env python3
"""Drift gate: ruleset uxLane ↔ suggestion classifier ↔ ENT.APP contracts."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from load_ruleset import load_ruleset  # noqa: E402
from suggestion_phases import VALID_UX_LANES, classify_ux_lane, ux_lane_for_rule  # noqa: E402

RULESET_PATH = LIB_DIR / "enterprise-app-ruleset.json"
ENT_APP_DIR = LIB_DIR.parents[2] / "docs" / "design" / "enterprise-app" / "rules"


class LaneDriftGateTests(unittest.TestCase):
    def test_every_rule_has_ux_lane_and_audit_lane(self) -> None:
        data = load_ruleset(RULESET_PATH)
        lanes = set()
        for row in data.get("rules", []):
            self.assertIn(row.get("auditLane"), {"deterministic", "ai"})
            self.assertIn(row.get("uxLane"), VALID_UX_LANES)
            lanes.add(row["uxLane"])
        for lane in VALID_UX_LANES:
            self.assertIn(lane, lanes)

    def test_classifier_matches_registry_for_all_rules(self) -> None:
        data = load_ruleset(RULESET_PATH)
        for row in data.get("rules", []):
            rid = row["id"]
            expected = row["uxLane"]
            resolved = classify_ux_lane({"rule_id": rid})
            self.assertEqual(
                resolved,
                expected,
                f"{rid}: registry={expected} classifier={resolved}",
            )
            self.assertEqual(ux_lane_for_rule(rid), expected)

    def test_ent_app_11_and_12_exist(self) -> None:
        for name in ("ENT.APP.11.yaml", "ENT.APP.12.yaml"):
            path = ENT_APP_DIR / name
            self.assertTrue(path.is_file(), f"missing {path}")


if __name__ == "__main__":
    unittest.main()
