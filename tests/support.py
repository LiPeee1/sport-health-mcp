from __future__ import annotations

import json
from typing import Any


def synthetic_motion_record() -> dict[str, Any]:
    start_ms = 1_704_067_200_000
    detail_lines = [
        "tp=lbs;k=0;lat=10.0000;lon=20.0000;alt=10",
        "tp=lbs;k=5;lat=10.0001;lon=20.0001;alt=11",
        "tp=lbs;k=10;lat=90;lon=-80;alt=0",
    ]
    for index in range(24):
        elapsed = index * 5
        cadence = 165 if index < 12 else 110
        heart_rate = 150 if index < 12 else 130
        detail_lines.extend(
            [
                f"tp=s-r;k={elapsed};v={cadence}",
                f"tp=h-r;k={elapsed};v={heart_rate}",
                f"tp=rs;k={elapsed};v=25",
            ]
        )
    summary = {
        "avgHeartRate": 140,
        "minHeartRate": 120,
        "maxHeartRate": 155,
        "avgPace": 400,
        "bestPace": 380,
        "avgStepRate": 138,
        "bestStepRate": 165,
        "wearSportData": {
            "etraining_effect": 20,
            "anaerobic_exercise_etraining_effect": 5,
            "load_peak": 20,
        },
        "mExtendTrackDataMap": {
            "pacesV2": json.dumps([{"dis": 300, "pace": 400}]),
        },
    }
    attribute = (
        "HW_EXT_TRACK_DETAIL@is"
        + "\n".join(detail_lines)
        + "&&HW_EXT_TRACK_SIMPLIFY@is"
        + json.dumps(summary)
    )
    return {
        "recordId": "synthetic-record",
        "dataId": "synthetic-data",
        "sportType": 4,
        "startTime": start_ms,
        "endTime": start_ms + 120_000,
        "timeZone": "+0000",
        "totalTime": 120_000,
        "totalDistance": 300,
        "totalCalories": 12_000,
        "totalSteps": 330,
        "attribute": attribute,
    }
