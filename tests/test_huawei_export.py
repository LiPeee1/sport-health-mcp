from __future__ import annotations

import unittest
from pathlib import Path

from sport_health_mcp.analysis import build_evidence_pack
from sport_health_mcp.importers.huawei.jsonio import load_huawei_json
from sport_health_mcp.importers.huawei.motion import parse_motion_record
from tests.support import synthetic_motion_record

INVALID_MOTION_FIXTURE = Path(__file__).parent / "fixtures" / "invalid_motion.json"


class HuaweiJsonTests(unittest.TestCase):
    def test_repairs_numeric_object_keys(self) -> None:
        self.assertEqual(
            load_huawei_json(INVALID_MOTION_FIXTURE)[0]["partTimeMap"],
            {"1.0": 100.0, "2.0": 220.0},
        )


class SyntheticExportTests(unittest.TestCase):
    def test_parses_export_without_personal_fixture(self) -> None:
        activity = parse_motion_record(synthetic_motion_record())

        self.assertEqual(activity.sport_type, "running")
        self.assertEqual(activity.distance_m, 300)
        self.assertEqual(len(activity.track_points), 2)
        self.assertEqual(activity.splits[0]["segment_distance_m"], 300)

    def test_evidence_contains_stable_report_contract(self) -> None:
        activity = parse_motion_record(synthetic_motion_record())
        evidence = build_evidence_pack(activity, [])

        self.assertEqual(evidence["evidence_schema_version"], "1.0")
        self.assertEqual(evidence["report_contract"]["format_version"], "1.0")
        self.assertEqual(
            evidence["report_contract"]["section_order"],
            ["核心判断", "表现分析", "身体反应", "训练建议"],
        )
        insight_codes = {item["code"] for item in evidence["derived_insights"]}
        self.assertIn("run_to_active_recovery_transition", insight_codes)


if __name__ == "__main__":
    unittest.main()
