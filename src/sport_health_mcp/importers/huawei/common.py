from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone, tzinfo
from typing import Any

SPORT_TYPES = {
    2: "other",
    3: "cycling",
    4: "running",
    5: "walking",
    10: "fitness",
    13: "standing",
    140: "workout",
    9999: "unknown",
}


def parse_timezone(value: str | None) -> tzinfo:
    if not value or len(value) != 5 or value[0] not in "+-":
        return UTC
    sign = 1 if value[0] == "+" else -1
    try:
        hours, minutes = int(value[1:3]), int(value[3:5])
    except ValueError:
        return UTC
    return timezone(sign * timedelta(hours=hours, minutes=minutes))


def epoch_ms(value: Any, timezone_text: str | None = None) -> datetime:
    seconds = float(value) / 1000
    return datetime.fromtimestamp(seconds, UTC).astimezone(parse_timezone(timezone_text))


def as_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
