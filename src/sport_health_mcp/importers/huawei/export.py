from __future__ import annotations

from pathlib import Path

from ...models import Activity, HealthObservation
from .detector import HuaweiExportLayout, detect_export
from .health import load_health_observations
from .motion import load_activities


class HuaweiExport:
    """Lazy, read-only view over one Huawei Health personal data export."""

    def __init__(self, root: str | Path):
        self.layout: HuaweiExportLayout = detect_export(root)
        self._activities: list[Activity] | None = None
        self._health: list[HealthObservation] | None = None

    @property
    def activities(self) -> list[Activity]:
        if self._activities is None:
            self._activities = load_activities(self.layout.motion_files)
        return self._activities

    @property
    def health_observations(self) -> list[HealthObservation]:
        if self._health is None:
            self._health = load_health_observations(self.layout.health_files)
        return self._health

    def get_activity(self, activity_id: str) -> Activity:
        for activity in self.activities:
            if activity.activity_id == activity_id:
                return activity
        raise KeyError(f"Unknown activity_id: {activity_id}")

    def inspect(self) -> dict[str, object]:
        return {
            **self.layout.to_dict(),
            "activity_count": len(self.activities),
            "health_loaded": self._health is not None,
        }
