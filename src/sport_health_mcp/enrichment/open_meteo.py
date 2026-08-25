from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

WEATHER_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "precipitation",
    "weather_code",
    "wind_speed_10m",
    "wind_direction_10m",
)
AIR_FIELDS = (
    "pm2_5",
    "pm10",
    "ozone",
    "us_aqi",
    "us_aqi_pm2_5",
    "us_aqi_pm10",
    "us_aqi_ozone",
    "uv_index",
)
WMO_WEATHER_TYPES = {
    0: "clear_sky",
    1: "mainly_clear",
    2: "partly_cloudy",
    3: "overcast",
    45: "fog",
    48: "rime_fog",
    51: "light_drizzle",
    53: "moderate_drizzle",
    55: "dense_drizzle",
    56: "light_freezing_drizzle",
    57: "dense_freezing_drizzle",
    61: "slight_rain",
    63: "moderate_rain",
    65: "heavy_rain",
    66: "light_freezing_rain",
    67: "heavy_freezing_rain",
    71: "slight_snow",
    73: "moderate_snow",
    75: "heavy_snow",
    77: "snow_grains",
    80: "slight_rain_showers",
    81: "moderate_rain_showers",
    82: "violent_rain_showers",
    85: "slight_snow_showers",
    86: "heavy_snow_showers",
    95: "thunderstorm",
    96: "thunderstorm_with_slight_hail",
    99: "thunderstorm_with_heavy_hail",
}


class OpenMeteoClient:
    """Small cached client for historical weather and air-quality context."""

    def __init__(self, cache_dir: str | Path = ".sport-health-cache", timeout_sec: float = 20):
        self.cache_dir = Path(cache_dir)
        self.timeout_sec = timeout_sec

    def get_activity_environment(
        self, latitude: float, longitude: float, start_time: datetime, end_time: datetime
    ) -> dict[str, Any]:
        common = {
            "latitude": round(latitude, 5),
            "longitude": round(longitude, 5),
            "start_date": start_time.date().isoformat(),
            "end_date": end_time.date().isoformat(),
            "timezone": "auto",
        }
        weather = self._request(
            "https://archive-api.open-meteo.com/v1/archive",
            {**common, "hourly": ",".join(WEATHER_FIELDS), "wind_speed_unit": "ms"},
        )
        air = self._request(
            "https://air-quality-api.open-meteo.com/v1/air-quality",
            {**common, "hourly": ",".join(AIR_FIELDS)},
        )
        weather_rows = _select_hours(weather.get("hourly", {}), start_time, end_time)
        for row in weather_rows:
            code = row.get("weather_code")
            row["weather_type"] = WMO_WEATHER_TYPES.get(code, "unknown")

        air_rows = _select_hours(air.get("hourly", {}), start_time, end_time)
        for row in air_rows:
            row["aqi"] = row.get("us_aqi")

        return {
            "location": {"latitude": latitude, "longitude": longitude},
            "interval": {"start": start_time.isoformat(), "end": end_time.isoformat()},
            "weather": weather_rows,
            "weather_units": weather.get("hourly_units", {}),
            "air_quality": air_rows,
            "air_quality_units": air.get("hourly_units", {}),
            "aqi_standard": "United States AQI",
            "data_character": {
                "weather": "modelled historical reanalysis, not an on-route sensor reading",
                "air_quality": "modelled CAMS data, not a ground-station measurement",
            },
            "attribution": {
                "text": "Weather data by Open-Meteo.com",
                "url": "https://open-meteo.com/",
                "license": "CC BY 4.0",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
            },
            "sources": ["Open-Meteo Historical Weather API", "Open-Meteo Air Quality API"],
        }

    def _request(self, base_url: str, params: dict[str, Any]) -> dict[str, Any]:
        url = f"{base_url}?{urlencode(params)}"
        cache_key = hashlib.sha256(url.encode()).hexdigest()
        cache_path = self.cache_dir / f"{cache_key}.json"
        if cache_path.exists():
            return json.loads(cache_path.read_text(encoding="utf-8"))
        request = Request(url, headers={"User-Agent": "sport-health-mcp/0.1"})
        with urlopen(request, timeout=self.timeout_sec) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return payload


def _select_hours(
    hourly: dict[str, Any], start_time: datetime, end_time: datetime
) -> list[dict[str, Any]]:
    times = hourly.get("time") or []
    rows: list[dict[str, Any]] = []
    for index, time_text in enumerate(times):
        timestamp = datetime.fromisoformat(time_text).replace(tzinfo=start_time.tzinfo)
        # Include the containing hour on each side of the activity interval.
        if (
            timestamp.hour == start_time.hour
            and timestamp.date() == start_time.date()
            or (start_time <= timestamp <= end_time)
        ):
            row = {"time": timestamp.isoformat()}
            for key, values in hourly.items():
                if key != "time" and isinstance(values, list) and index < len(values):
                    row[key] = values[index]
            rows.append(row)
    return rows
