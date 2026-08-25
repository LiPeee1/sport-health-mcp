from __future__ import annotations

from datetime import timedelta
from statistics import median
from typing import Any

from .analysis import build_evidence_pack
from .analysis.health import summarize_days
from .enrichment import OpenMeteoClient
from .importers.huawei import HuaweiExport


class SportHealthService:
    def __init__(self, export_dir: str, *, environment_client: OpenMeteoClient | None = None):
        self.export = HuaweiExport(export_dir)
        self.environment_client = environment_client or OpenMeteoClient()

    def list_activities(
        self, sport_type: str | None = None, limit: int = 50
    ) -> list[dict[str, Any]]:
        activities = self.export.activities
        if sport_type:
            activities = [activity for activity in activities if activity.sport_type == sport_type]
        return [activity.summary() for activity in activities[: max(1, min(limit, 200))]]

    def get_activity_summary(self, activity_id: str) -> dict[str, Any]:
        return self.export.get_activity(activity_id).summary()

    def get_activity_track(
        self, activity_id: str, offset: int = 0, limit: int = 1000
    ) -> dict[str, Any]:
        activity = self.export.get_activity(activity_id)
        points = activity.track_points[max(0, offset) : max(0, offset) + max(1, min(limit, 5000))]
        return {
            "activity_id": activity_id,
            "total": len(activity.track_points),
            "offset": max(0, offset),
            "points": [
                {
                    "timestamp": point.timestamp.isoformat(),
                    "latitude": point.latitude,
                    "longitude": point.longitude,
                    "altitude_m": point.altitude_m,
                }
                for point in points
            ],
        }

    def get_activity_samples(
        self, activity_id: str, metric: str | None = None, offset: int = 0, limit: int = 1000
    ) -> dict[str, Any]:
        activity = self.export.get_activity(activity_id)
        samples = activity.metric_samples
        if metric:
            samples = [sample for sample in samples if sample.metric == metric]
        start = max(0, offset)
        selected = samples[start : start + max(1, min(limit, 5000))]
        return {
            "activity_id": activity_id,
            "metric": metric,
            "total": len(samples),
            "offset": start,
            "samples": [
                {
                    "timestamp": sample.timestamp.isoformat(),
                    "metric": sample.metric,
                    "value": sample.value,
                    "unit": sample.unit,
                }
                for sample in selected
            ],
        }

    def get_health_context(
        self, activity_id: str, days_before: int = 1, days_after: int = 1
    ) -> list[dict[str, Any]]:
        activity = self.export.get_activity(activity_id)
        summaries = summarize_days(
            self.export.health_observations,
            activity.start_time.date() - timedelta(days=max(0, days_before)),
            activity.start_time.date() + timedelta(days=max(0, days_after)),
        )
        return [summary.to_dict() for summary in summaries]

    def get_activity_environment(self, activity_id: str) -> dict[str, Any]:
        activity = self.export.get_activity(activity_id)
        if not activity.track_points:
            raise ValueError("This activity has no valid GPS track points")
        # Median resists isolated device sentinel coordinates and GPS jumps.
        latitude = median(point.latitude for point in activity.track_points)
        longitude = median(point.longitude for point in activity.track_points)
        return self.environment_client.get_activity_environment(
            latitude, longitude, activity.start_time, activity.end_time
        )

    def get_report_evidence_pack(
        self, activity_id: str, include_environment: bool = False
    ) -> dict[str, Any]:
        activity = self.export.get_activity(activity_id)
        context = summarize_days(
            self.export.health_observations,
            activity.start_time.date() - timedelta(days=1),
            activity.start_time.date() + timedelta(days=1),
        )
        environment = self.get_activity_environment(activity_id) if include_environment else None
        return build_evidence_pack(activity, context, environment)
