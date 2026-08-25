from __future__ import annotations

from datetime import datetime
from statistics import fmean, median, pstdev
from typing import Any

from ..models import Activity, DailyHealthSummary, MetricSample
from ..reporting import get_report_contract


def _values(activity: Activity, metric: str) -> list[MetricSample]:
    return [sample for sample in activity.metric_samples if sample.metric == metric]


def _stability(samples: list[MetricSample]) -> dict[str, float | int | None]:
    values = [sample.value for sample in samples if sample.value >= 0]
    if not values:
        return {"samples": 0, "avg": None, "standard_deviation": None, "cv_percent": None}
    average = fmean(values)
    deviation = pstdev(values) if len(values) > 1 else 0.0
    return {
        "samples": len(values),
        "avg": round(average, 2),
        "standard_deviation": round(deviation, 2),
        "cv_percent": round(deviation / average * 100, 2) if average else None,
    }


def _heart_rate_drift(samples: list[MetricSample]) -> dict[str, float | int | None]:
    if len(samples) < 10:
        return {
            "samples": len(samples),
            "first_half_avg_bpm": None,
            "second_half_avg_bpm": None,
            "drift_percent": None,
        }
    midpoint = len(samples) // 2
    first = fmean(sample.value for sample in samples[:midpoint])
    second = fmean(sample.value for sample in samples[midpoint:])
    return {
        "samples": len(samples),
        "first_half_avg_bpm": round(first, 2),
        "second_half_avg_bpm": round(second, 2),
        "drift_percent": round((second - first) / first * 100, 2) if first else None,
    }


def _metric(summary: DailyHealthSummary, name: str, field: str = "avg") -> float | None:
    value = summary.metrics.get(name, {}).get(field)
    return float(value) if isinstance(value, (int, float)) else None


def _change_percent(current: float | None, baseline: float | None) -> float | None:
    if current is None or baseline in (None, 0):
        return None
    return round((current - baseline) / baseline * 100, 2)


def _sleep_minutes(summary: DailyHealthSummary) -> float | None:
    stages = [
        _metric(summary, "sleep_light", "total_min"),
        _metric(summary, "sleep_deep", "total_min"),
        _metric(summary, "sleep_rem", "total_min"),
    ]
    values = [value for value in stages if value is not None]
    return round(sum(values), 2) if values else None


def _sustained_slowdown(cadence: list[MetricSample]) -> datetime | None:
    ordered = sorted(cadence, key=lambda sample: sample.timestamp)
    for index in range(len(ordered) - 11):
        if median(sample.value for sample in ordered[index : index + 12]) < 130:
            return ordered[index].timestamp
    return None


def _phase_analysis(heart_rate: list[MetricSample], cadence: list[MetricSample]) -> dict[str, Any]:
    cutoff = _sustained_slowdown(cadence)
    if cutoff is None:
        return {"sustained_slowdown_at": None}

    def average(samples: list[MetricSample], before: bool) -> float | None:
        values = [sample.value for sample in samples if (sample.timestamp < cutoff) == before]
        return round(fmean(values), 2) if values else None

    return {
        "sustained_slowdown_at": cutoff.isoformat(),
        "before": {
            "heart_rate_avg_bpm": average(heart_rate, True),
            "cadence_avg_spm": average(cadence, True),
        },
        "after": {
            "heart_rate_avg_bpm": average(heart_rate, False),
            "cadence_avg_spm": average(cadence, False),
        },
    }


def _aqi_category(aqi: float) -> str:
    if aqi <= 50:
        return "good"
    if aqi <= 100:
        return "moderate"
    if aqi <= 150:
        return "unhealthy_for_sensitive_groups"
    if aqi <= 200:
        return "unhealthy"
    if aqi <= 300:
        return "very_unhealthy"
    return "hazardous"


def _derived_insights(
    activity: Activity,
    heart_rate: list[MetricSample],
    cadence: list[MetricSample],
    health_context: list[DailyHealthSummary],
    environment: dict[str, Any] | None,
    phases: dict[str, Any],
) -> list[dict[str, Any]]:
    insights: list[dict[str, Any]] = []
    before = phases.get("before")
    after = phases.get("after")
    if isinstance(before, dict) and isinstance(after, dict):
        before_cadence = before.get("cadence_avg_spm")
        after_cadence = after.get("cadence_avg_spm")
        before_hr = before.get("heart_rate_avg_bpm")
        after_hr = after.get("heart_rate_avg_bpm")
        if before_cadence and after_cadence and before_hr and after_hr:
            insights.append(
                {
                    "code": "run_to_active_recovery_transition",
                    "category": "session_structure",
                    "confidence": "high",
                    "conclusion": "The record contains a sustained run followed by walking or active recovery; whole-session pace and cadence should not be treated as continuous-running performance.",
                    "evidence": [
                        f"Sustained cadence slowdown began at {phases['sustained_slowdown_at']}.",
                        f"Cadence changed from {before_cadence:.2f} to {after_cadence:.2f} spm.",
                        f"Heart rate changed from {before_hr:.2f} to {after_hr:.2f} bpm.",
                    ],
                    "limitations": [
                        "Phase labels are inferred from wearable cadence, not user annotations."
                    ],
                }
            )

    if len(health_context) >= 2:
        prior, event = health_context[0], health_context[1]
        rhr_change = _change_percent(
            _metric(event, "resting_heart_rate"), _metric(prior, "resting_heart_rate")
        )
        hrv_change = _change_percent(_metric(event, "hrv_rmssd"), _metric(prior, "hrv_rmssd"))
        sleep_change = None
        event_sleep, prior_sleep = _sleep_minutes(event), _sleep_minutes(prior)
        if event_sleep is not None and prior_sleep is not None:
            sleep_change = round(event_sleep - prior_sleep, 2)
        if rhr_change is not None and hrv_change is not None:
            insights.append(
                {
                    "code": "pre_activity_readiness_shift",
                    "category": "readiness",
                    "confidence": "low",
                    "conclusion": "Pre-activity autonomic markers were mildly less favorable than the preceding day, so peak-performance readiness may have been reduced.",
                    "evidence": [
                        f"Resting heart rate changed {rhr_change:+.2f}% day over day.",
                        f"HRV RMSSD changed {hrv_change:+.2f}% day over day.",
                        f"Main sleep-stage total changed {sleep_change:+.0f} minutes."
                        if sleep_change is not None
                        else "Comparable sleep-stage totals were unavailable.",
                    ],
                    "limitations": [
                        "A one-day comparison is not a personal baseline.",
                        "Daily summaries may mix measurements from different times of day.",
                    ],
                }
            )

    if len(health_context) >= 3:
        event, following = health_context[1], health_context[2]
        rhr_change = _change_percent(
            _metric(following, "resting_heart_rate"), _metric(event, "resting_heart_rate")
        )
        hrv_change = _change_percent(_metric(following, "hrv_rmssd"), _metric(event, "hrv_rmssd"))
        if rhr_change is not None and hrv_change is not None:
            conclusion = (
                "Next-day autonomic markers rebounded rather than showing persistent suppression after this session."
                if rhr_change <= 0 and hrv_change >= 0
                else "Next-day autonomic markers do not show a clear recovery rebound."
            )
            insights.append(
                {
                    "code": "next_day_recovery_response",
                    "category": "recovery",
                    "confidence": "moderate",
                    "conclusion": conclusion,
                    "evidence": [
                        f"Resting heart rate changed {rhr_change:+.2f}% on the following day.",
                        f"HRV RMSSD changed {hrv_change:+.2f}% on the following day.",
                    ],
                    "limitations": [
                        "One following day cannot establish recovery capacity or training adaptation."
                    ],
                }
            )

    if environment:
        weather = (environment.get("weather") or [{}])[0]
        air = (environment.get("air_quality") or [{}])[0]
        apparent = weather.get("apparent_temperature")
        aqi = air.get("us_aqi")
        if isinstance(apparent, (int, float)) and apparent >= 32:
            insights.append(
                {
                    "code": "high_thermal_load",
                    "category": "environment",
                    "confidence": "moderate",
                    "conclusion": "The session occurred under substantial thermal stress that likely increased cardiovascular strain at a given running pace.",
                    "evidence": [
                        f"Air temperature was {weather.get('temperature_2m')} C and apparent temperature was {apparent} C.",
                        f"Relative humidity was {weather.get('relative_humidity_2m')}% with wind speed {weather.get('wind_speed_10m')} m/s.",
                    ],
                    "limitations": [
                        "Weather values are gridded model estimates, not on-body measurements."
                    ],
                }
            )
        if isinstance(aqi, (int, float)) and aqi > 100:
            component_fields = {
                "PM2.5": air.get("us_aqi_pm2_5"),
                "PM10": air.get("us_aqi_pm10"),
                "ozone": air.get("us_aqi_ozone"),
            }
            available = {key: value for key, value in component_fields.items() if value is not None}
            driver = max(available, key=available.get) if available else "unresolved pollutant"
            insights.append(
                {
                    "code": "elevated_air_pollution_load",
                    "category": "environment",
                    "confidence": "moderate",
                    "conclusion": f"Modelled air quality was {_aqi_category(float(aqi))}; {driver} was the highest available component index, making hard outdoor exercise poorly timed.",
                    "evidence": [
                        f"US AQI was {aqi}; component indices were {available}.",
                        f"PM2.5 was {air.get('pm2_5')} ug/m3, PM10 {air.get('pm10')} ug/m3, and ozone {air.get('ozone')} ug/m3.",
                    ],
                    "limitations": [
                        "Air quality is modelled at coarse spatial resolution and should be checked against a local monitoring station when decisions are high stakes."
                    ],
                }
            )
        if (
            isinstance(apparent, (int, float))
            and apparent >= 32
            and isinstance(aqi, (int, float))
            and aqi > 150
        ):
            insights.append(
                {
                    "code": "compound_environmental_stressor",
                    "category": "cross_domain",
                    "confidence": "moderate",
                    "conclusion": "Heat and air pollution formed a compound external load, so the recorded heart-rate cost should not be interpreted as fitness alone.",
                    "evidence": [
                        f"Apparent temperature was {apparent} C while US AQI was {aqi}.",
                        f"Recorded average and maximum heart rates were {activity.avg_heart_rate_bpm} and {activity.max_heart_rate_bpm} bpm.",
                    ],
                    "limitations": [
                        "Age, personal maximum heart rate, symptoms, hydration, and laboratory-grade exposure data are unavailable."
                    ],
                }
            )
    return insights


def build_evidence_pack(
    activity: Activity,
    health_context: list[DailyHealthSummary],
    environment: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build deterministic evidence for an Agent; this function does not diagnose disease."""
    heart_rate = _values(activity, "heart_rate")
    cadence = _values(activity, "cadence")
    speed = _values(activity, "speed")
    flags: list[dict[str, str]] = []
    phases = _phase_analysis(heart_rate, cadence)

    drift = _heart_rate_drift(heart_rate)
    if isinstance(drift.get("drift_percent"), float) and drift["drift_percent"] > 10:
        flags.append(
            {
                "code": "heart_rate_drift",
                "severity": "attention",
                "evidence": f"Second-half heart rate was {drift['drift_percent']}% above the first half.",
            }
        )
    if activity.max_heart_rate_bpm and activity.max_heart_rate_bpm >= 190:
        flags.append(
            {
                "code": "high_recorded_heart_rate",
                "severity": "attention",
                "evidence": f"Recorded maximum heart rate was {activity.max_heart_rate_bpm:.0f} bpm.",
            }
        )

    return {
        "evidence_schema_version": "1.0",
        "scope": "post_activity_sport_analysis",
        "medical_disclaimer": "For exercise review only; not a medical diagnosis or treatment recommendation.",
        "activity": activity.summary(),
        "performance": {
            "heart_rate_drift": drift,
            "cadence_stability": _stability(cadence),
            "speed_stability": _stability(speed),
            "phases": phases,
        },
        "health_context": [summary.to_dict() for summary in health_context],
        "environment": environment,
        "derived_insights": _derived_insights(
            activity, heart_rate, cadence, health_context, environment, phases
        ),
        "attention_flags": flags,
        "report_contract": get_report_contract(),
    }
