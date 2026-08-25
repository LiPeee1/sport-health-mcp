from __future__ import annotations

import argparse
import asyncio
import json

from mcp import Client

from sport_health_mcp.server import mcp


def structured_result(call_result):
    content = call_result.structured_content
    if content is None:
        messages = [getattr(item, "text", repr(item)) for item in call_result.content]
        raise RuntimeError("MCP tool returned no structured content: " + " | ".join(messages))
    if isinstance(content, dict) and set(content) == {"result"}:
        return content["result"]
    return content


async def fetch(activity_date: str, include_environment: bool = False) -> dict[str, object]:
    async with Client(mcp) as client:
        listing = await client.call_tool("list_activities", {"sport_type": "running", "limit": 100})
        activities = structured_result(listing)
        activity = next(item for item in activities if item["start_time"].startswith(activity_date))
        activity_id = activity["activity_id"]
        evidence = await client.call_tool(
            "get_report_evidence_pack",
            {"activity_id": activity_id, "include_environment": include_environment},
        )
        return {
            "activity_id": activity_id,
            "evidence": structured_result(evidence),
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("activity_date", help="Local activity date in YYYY-MM-DD format")
    parser.add_argument("--include-environment", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            asyncio.run(fetch(args.activity_date, args.include_environment)), ensure_ascii=True
        )
    )


if __name__ == "__main__":
    main()
