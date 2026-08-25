from __future__ import annotations

import unittest
from unittest.mock import patch

from mcp import Client

from sport_health_mcp import server


class SyntheticService:
    def list_activities(self, sport_type=None, limit=50):
        return [{"activity_id": "synthetic-activity", "sport_type": "running", "distance_m": 300}]


class MCPServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_lists_and_calls_tools_with_synthetic_export(self) -> None:
        with patch.object(server, "_service", return_value=SyntheticService()):
            async with Client(server.mcp) as client:
                listing = await client.list_tools()
                names = {tool.name for tool in listing.tools}
                self.assertIn("get_report_evidence_pack", names)
                self.assertIn("get_report_contract", names)

                result = await client.call_tool(
                    "list_activities", {"sport_type": "running", "limit": 5}
                )
                self.assertFalse(result.is_error)
                self.assertEqual(result.structured_content["result"][0]["distance_m"], 300)


if __name__ == "__main__":
    unittest.main()
