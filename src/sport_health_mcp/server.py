from __future__ import annotations

from functools import lru_cache
from typing import Any

from mcp.server.mcpserver import MCPServer

from .config import resolve_export_dir
from .reporting import get_report_contract as build_report_contract
from .service import SportHealthService

mcp = MCPServer(
    "Sport Health Analysis",
    instructions=(
        "Read-only analysis of a local Huawei Health export. Use list_activities first, then "
        "get_report_evidence_pack for a report-ready evidence set. Follow its report_contract "
        "when writing the final report. Treat outputs as exercise analysis, not medical diagnosis."
    ),
)


@lru_cache(maxsize=1)
def _service() -> SportHealthService:
    return SportHealthService(resolve_export_dir())


@mcp.tool()
def inspect_huawei_export() -> dict[str, object]:
    """Check the configured Huawei export and report available source-file counts."""
    return _service().export.inspect()


@mcp.tool()
def list_activities(sport_type: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    """List imported activities. Optionally filter by running, walking, cycling, fitness, or workout."""
    return _service().list_activities(sport_type=sport_type, limit=limit)


@mcp.tool()
def get_activity_summary(activity_id: str) -> dict[str, Any]:
    """Get normalized summary metrics for one activity."""
    return _service().get_activity_summary(activity_id)


@mcp.tool()
def get_activity_track(activity_id: str, offset: int = 0, limit: int = 1000) -> dict[str, Any]:
    """Get a paginated GPS track with timestamps and altitude for one activity."""
    return _service().get_activity_track(activity_id, offset=offset, limit=limit)


@mcp.tool()
def get_activity_samples(
    activity_id: str, metric: str | None = None, offset: int = 0, limit: int = 1000
) -> dict[str, Any]:
    """Get paginated heart_rate, cadence, speed, altitude, or pace samples."""
    return _service().get_activity_samples(activity_id, metric=metric, offset=offset, limit=limit)


@mcp.tool()
def get_health_context(
    activity_id: str, days_before: int = 1, days_after: int = 1
) -> list[dict[str, Any]]:
    """Get daily health summaries around an activity, including sleep, HRV, stress, heart rate, and SpO2."""
    return _service().get_health_context(
        activity_id, days_before=days_before, days_after=days_after
    )


@mcp.tool()
def get_activity_environment(activity_id: str) -> dict[str, Any]:
    """Fetch cached historical weather and air-quality context from Open-Meteo."""
    return _service().get_activity_environment(activity_id)


@mcp.tool()
def get_report_evidence_pack(activity_id: str, include_environment: bool = False) -> dict[str, Any]:
    """Build deterministic facts, context, flags, and guidance for a post-activity Agent report."""
    return _service().get_report_evidence_pack(activity_id, include_environment=include_environment)


@mcp.tool()
def get_report_contract() -> dict[str, Any]:
    """Return the stable structure and writing rules for end-user activity reports."""
    return build_report_contract()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
