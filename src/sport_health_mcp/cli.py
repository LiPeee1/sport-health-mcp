from __future__ import annotations

import argparse
import json
from typing import Any

from .config import resolve_export_dir
from .service import SportHealthService


def _print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect a Huawei Health export locally")
    parser.add_argument("--export-dir", help="Path to HUAWEI_HEALTH_* directory")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("inspect")
    list_parser = subparsers.add_parser("list")
    list_parser.add_argument("--sport-type")
    summary_parser = subparsers.add_parser("summary")
    summary_parser.add_argument("activity_id")
    evidence_parser = subparsers.add_parser("evidence")
    evidence_parser.add_argument("activity_id")
    evidence_parser.add_argument("--environment", action="store_true")
    args = parser.parse_args()

    service = SportHealthService(resolve_export_dir(args.export_dir))
    if args.command == "inspect":
        _print_json(service.export.inspect())
    elif args.command == "list":
        _print_json(service.list_activities(sport_type=args.sport_type))
    elif args.command == "summary":
        _print_json(service.get_activity_summary(args.activity_id))
    elif args.command == "evidence":
        _print_json(
            service.get_report_evidence_pack(args.activity_id, include_environment=args.environment)
        )


if __name__ == "__main__":
    main()
