from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from datetime import timedelta
from pathlib import Path
from typing import Any

from ...models import Activity, MetricSample, TrackPoint
from .common import SPORT_TYPES, as_float, epoch_ms
from .jsonio import load_huawei_json

DETAIL_MARKER = "HW_EXT_TRACK_DETAIL@is"
SUMMARY_MARKER = "&&HW_EXT_TRACK_SIMPLIFY@is"


def _parse_fields(line: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for part in line.strip().split(";"):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        values[key] = value
    return values


def _sample_time(raw: str | None, start_time, *, seconds_hint: bool = False):
    value = as_float(raw)
    if value is None:
        return start_time
    if value >= 100_000_000_000:
        return epoch_ms(value, start_time.strftime("%z"))
    if value >= 1_000_000_000:
        return epoch_ms(value * 1000, start_time.strftime("%z"))
    # Huawei uses elapsed seconds for track-series keys.
    return start_time + timedelta(
        seconds=value if seconds_hint or value < 100_000 else value / 1000
    )


def _extract_attribute(
    attribute: str, start_time
) -> tuple[dict[str, Any], list[TrackPoint], list[MetricSample]]:
    detail, _, summary_text = attribute.partition(SUMMARY_MARKER)
    detail = detail.removeprefix(DETAIL_MARKER)

    summary: dict[str, Any] = {}
    if summary_text.strip():
        try:
            summary = json.loads(summary_text.strip())
        except json.JSONDecodeError:
            summary = {}

    track_points: list[TrackPoint] = []
    samples: list[MetricSample] = []
    metric_specs = {
        "h-r": ("heart_rate", "v", "bpm"),
        "s-r": ("cadence", "v", "steps/min"),
        "alti": ("altitude", "v", "m"),
        "rs": ("speed", "v", "dm/s"),
        "r-pm": ("pace", "v", "s/km"),
    }

    for line in detail.splitlines():
        fields = _parse_fields(line)
        point_type = fields.get("tp")
        if point_type == "lbs":
            latitude = as_float(fields.get("lat"))
            longitude = as_float(fields.get("lon"))
            if (
                latitude is None
                or longitude is None
                or not (-90 < latitude < 90 and -180 < longitude < 180)
                or (latitude == 0 and longitude == 0)
            ):
                continue
            track_points.append(
                TrackPoint(
                    timestamp=_sample_time(fields.get("t") or fields.get("k"), start_time),
                    latitude=latitude,
                    longitude=longitude,
                    altitude_m=as_float(fields.get("alt")),
                )
            )
        elif point_type in metric_specs:
            metric, value_key, unit = metric_specs[point_type]
            value = as_float(fields.get(value_key))
            if value is None:
                continue
            if metric == "speed":
                value /= 10
                unit = "m/s"
            samples.append(
                MetricSample(
                    timestamp=_sample_time(fields.get("k"), start_time, seconds_hint=True),
                    metric=metric,
                    value=value,
                    unit=unit,
                )
            )
    return summary, track_points, samples


def _activity_id(record: dict[str, Any]) -> str:
    identity = (
        f"{record.get('recordId', '')}:{record.get('startTime', '')}:{record.get('dataId', '')}"
    )
    return "huawei-" + hashlib.sha256(identity.encode()).hexdigest()[:16]


def _parse_splits(summary: dict[str, Any]) -> list[dict[str, float | int]]:
    extended = summary.get("mExtendTrackDataMap")
    if not isinstance(extended, dict):
        return []
    raw_splits = extended.get("pacesV2")
    if not isinstance(raw_splits, str):
        return []
    try:
        values = json.loads(raw_splits)
    except json.JSONDecodeError:
        return []
    splits: list[dict[str, float | int]] = []
    previous_distance = 0.0
    for index, value in enumerate(values, start=1):
        if not isinstance(value, dict):
            continue
        end_distance = as_float(value.get("dis"))
        pace = as_float(value.get("pace"))
        if end_distance is None or pace is None or end_distance <= previous_distance:
            continue
        splits.append(
            {
                "split_number": index,
                "segment_distance_m": round(end_distance - previous_distance, 2),
                "end_distance_m": round(end_distance, 2),
                "pace_sec_per_km": round(pace, 2),
            }
        )
        previous_distance = end_distance
    return splits


def parse_motion_record(record: dict[str, Any]) -> Activity:
    timezone_text = str(record.get("timeZone") or "+0000")
    start_time = epoch_ms(record["startTime"], timezone_text)
    end_time = epoch_ms(record["endTime"], timezone_text)
    summary, track_points, samples = _extract_attribute(
        str(record.get("attribute") or ""), start_time
    )
    wear = summary.get("wearSportData") if isinstance(summary.get("wearSportData"), dict) else {}

    sport_code = int(record.get("sportType") or summary.get("sportType") or 9999)
    return Activity(
        activity_id=_activity_id(record),
        sport_type=SPORT_TYPES.get(sport_code, f"sport_{sport_code}"),
        sport_type_code=sport_code,
        start_time=start_time,
        end_time=end_time,
        duration_sec=float(record.get("totalTime", 0)) / 1000,
        distance_m=float(record.get("totalDistance", 0)),
        calories_kcal=_scaled(record.get("totalCalories"), 1000),
        total_steps=_as_int(record.get("totalSteps")),
        avg_heart_rate_bpm=as_float(summary.get("avgHeartRate")),
        min_heart_rate_bpm=as_float(summary.get("minHeartRate")),
        max_heart_rate_bpm=as_float(summary.get("maxHeartRate")),
        avg_pace_sec_per_km=as_float(summary.get("avgPace")),
        best_pace_sec_per_km=as_float(summary.get("bestPace")),
        avg_cadence_spm=as_float(summary.get("avgStepRate")),
        best_cadence_spm=as_float(summary.get("bestStepRate")),
        ascent_m=_scaled(summary.get("creepingWave"), 10),
        descent_m=_scaled(summary.get("mTotalDescent"), 10),
        min_altitude_m=as_float(summary.get("mMinAlti")),
        max_altitude_m=as_float(summary.get("mMaxAlti")),
        training_effect=_scaled(wear.get("etraining_effect"), 10),
        anaerobic_training_effect=_scaled(wear.get("anaerobic_exercise_etraining_effect"), 10),
        training_load=as_float(wear.get("load_peak")),
        recovery_time_raw=as_float(wear.get("recovery_time")),
        splits=_parse_splits(summary),
        timezone=timezone_text,
        track_points=track_points,
        metric_samples=samples,
    )


def _scaled(value: Any, divisor: float) -> float | None:
    number = as_float(value)
    return None if number is None else number / divisor


def _as_int(value: Any) -> int | None:
    number = as_float(value)
    return None if number is None else int(number)


def load_activities(paths: Iterable[Path]) -> list[Activity]:
    activities: dict[str, Activity] = {}
    for path in paths:
        records = load_huawei_json(path)
        if not isinstance(records, list):
            continue
        for record in records:
            if not isinstance(record, dict) or "startTime" not in record or "endTime" not in record:
                continue
            activity = parse_motion_record(record)
            activities[activity.activity_id] = activity
    return sorted(activities.values(), key=lambda item: item.start_time, reverse=True)
