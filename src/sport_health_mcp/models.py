from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass(slots=True)
class TrackPoint:
    timestamp: datetime
    latitude: float
    longitude: float
    altitude_m: float | None = None


@dataclass(slots=True)
class MetricSample:
    timestamp: datetime
    metric: str
    value: float
    unit: str


@dataclass(slots=True)
class Activity:
    activity_id: str
    sport_type: str
    sport_type_code: int
    start_time: datetime
    end_time: datetime
    duration_sec: float
    distance_m: float
    calories_kcal: float | None = None
    total_steps: int | None = None
    avg_heart_rate_bpm: float | None = None
    min_heart_rate_bpm: float | None = None
    max_heart_rate_bpm: float | None = None
    avg_pace_sec_per_km: float | None = None
    best_pace_sec_per_km: float | None = None
    avg_cadence_spm: float | None = None
    best_cadence_spm: float | None = None
    ascent_m: float | None = None
    descent_m: float | None = None
    min_altitude_m: float | None = None
    max_altitude_m: float | None = None
    training_effect: float | None = None
    anaerobic_training_effect: float | None = None
    training_load: float | None = None
    recovery_time_raw: float | None = None
    splits: list[dict[str, float | int]] = field(default_factory=list)
    timezone: str = "+0800"
    source: str = "huawei_health_export"
    track_points: list[TrackPoint] = field(default_factory=list, repr=False)
    metric_samples: list[MetricSample] = field(default_factory=list, repr=False)

    def summary(self) -> dict[str, Any]:
        result = asdict(self)
        result.pop("track_points")
        result.pop("metric_samples")
        result["start_time"] = self.start_time.isoformat()
        result["end_time"] = self.end_time.isoformat()
        result["track_point_count"] = len(self.track_points)
        result["metric_sample_count"] = len(self.metric_samples)
        return result


@dataclass(slots=True)
class HealthObservation:
    timestamp: datetime
    metric: str
    value: float
    unit: str | None = None
    end_time: datetime | None = None


@dataclass(slots=True)
class DailyHealthSummary:
    day: date
    metrics: dict[str, dict[str, float | int | None]]

    def to_dict(self) -> dict[str, Any]:
        return {"date": self.day.isoformat(), "metrics": self.metrics}
