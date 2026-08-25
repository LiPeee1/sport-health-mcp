from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from ...models import HealthObservation
from .common import as_float, epoch_ms
from .jsonio import load_huawei_json

METRIC_ALIASES = {
    "DATA_POINT_DYNAMIC_HEARTRATE": "heart_rate",
    "DYNAMIC_HEART_RATE": "heart_rate",
    "DATA_POINT_NEW_REST_HEARTRATE": "resting_heart_rate",
    "RESTING_HEART_RATE": "resting_heart_rate",
    "HEART_RATE_VARIABILITY": "hrv_rmssd",
    "STRESS_DATA": "stress",
    "STRESS": "stress",
    "BLOOD_OXYGEN_SATURATION": "spo2",
    "PROFESSIONAL_SLEEP_DEEP": "sleep_deep",
    "PROFESSIONAL_SLEEP_SHALLOW": "sleep_light",
    "PROFESSIONAL_SLEEP_DREAM": "sleep_rem",
    "PROFESSIONAL_SLEEP_WAKE": "sleep_awake",
    "PROFESSIONAL_SLEEP_NOON": "sleep_nap",
}

VALUE_FIELDS = {
    "heart_rate": ("bpm",),
    "resting_heart_rate": ("restBpm", "bpm"),
    "hrv_rmssd": ("heartRateVariabilityRMSSD",),
    "stress": ("stressScore", "score"),
    "spo2": ("avgSaturation", "spo2"),
}

UNITS = {
    "heart_rate": "bpm",
    "resting_heart_rate": "bpm",
    "hrv_rmssd": "ms",
    "stress": "score",
    "spo2": "%",
    "sleep_deep": "min",
    "sleep_light": "min",
    "sleep_rem": "min",
    "sleep_awake": "min",
    "sleep_nap": "min",
}


def _decode_value(raw: Any) -> Any:
    if not isinstance(raw, str):
        return raw
    text = raw.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _metric_value(metric: str, raw: Any, duration_min: float) -> float | None:
    if metric.startswith("sleep_"):
        return duration_min
    decoded = _decode_value(raw)
    direct = as_float(decoded)
    if direct is not None:
        return direct
    if isinstance(decoded, dict):
        for field in VALUE_FIELDS.get(metric, ()):
            value = as_float(decoded.get(field))
            if value is not None:
                return value
    return None


def load_health_observations(paths: Iterable[Path]) -> list[HealthObservation]:
    observations: dict[tuple[str, int], HealthObservation] = {}
    for path in paths:
        records = load_huawei_json(path)
        if not isinstance(records, list):
            continue
        for record in records:
            if not isinstance(record, dict):
                continue
            timezone_text = str(record.get("timeZone") or "+0000")
            for sample in record.get("samplePoints") or []:
                if not isinstance(sample, dict):
                    continue
                metric = METRIC_ALIASES.get(str(sample.get("key")))
                if metric is None or sample.get("startTime") is None:
                    continue
                timestamp = epoch_ms(sample["startTime"], timezone_text)
                end_time = epoch_ms(sample.get("endTime", sample["startTime"]), timezone_text)
                duration_min = max(0.0, (end_time - timestamp).total_seconds() / 60)
                value = _metric_value(metric, sample.get("value"), duration_min)
                if value is None:
                    continue
                key = (metric, int(timestamp.timestamp()))
                observations[key] = HealthObservation(
                    timestamp=timestamp,
                    end_time=end_time,
                    metric=metric,
                    value=value,
                    unit=UNITS.get(metric),
                )
    return sorted(observations.values(), key=lambda item: item.timestamp)
