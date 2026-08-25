from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from statistics import fmean

from ..models import DailyHealthSummary, HealthObservation


def summarize_days(
    observations: Iterable[HealthObservation], start_day: date, end_day: date
) -> list[DailyHealthSummary]:
    grouped: dict[date, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for observation in observations:
        day = observation.timestamp.date()
        if start_day <= day <= end_day:
            grouped[day][observation.metric].append(observation.value)

    summaries: list[DailyHealthSummary] = []
    day = start_day
    while day <= end_day:
        metrics: dict[str, dict[str, float | int | None]] = {}
        for metric, values in grouped.get(day, {}).items():
            if metric.startswith("sleep_"):
                metrics[metric] = {"total_min": round(sum(values), 2), "samples": len(values)}
            else:
                metrics[metric] = {
                    "avg": round(fmean(values), 2),
                    "min": round(min(values), 2),
                    "max": round(max(values), 2),
                    "samples": len(values),
                }
        summaries.append(DailyHealthSummary(day=day, metrics=metrics))
        day += timedelta(days=1)
    return summaries
