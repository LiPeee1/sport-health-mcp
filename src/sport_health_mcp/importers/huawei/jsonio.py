from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_NUMERIC_OBJECT_KEY = re.compile(r"(?P<prefix>[{,])(?P<space>\s*)(?P<key>-?\d+(?:\.\d+)?)\s*:")


class HuaweiJSONError(ValueError):
    """Raised when an exported Huawei JSON file cannot be decoded."""


def load_huawei_json(path: Path) -> Any:
    """Load JSON, repairing Huawei's unquoted numeric map keys when necessary."""
    raw = path.read_text(encoding="utf-8-sig")
    if not raw.strip():
        return []
    try:
        return json.loads(raw)
    except json.JSONDecodeError as original_error:
        repaired = _NUMERIC_OBJECT_KEY.sub(
            lambda match: '{}{}"{}":'.format(
                match.group("prefix"), match.group("space"), match.group("key")
            ),
            raw,
        )
        try:
            return json.loads(repaired)
        except json.JSONDecodeError as repaired_error:
            raise HuaweiJSONError(
                f"Cannot decode Huawei export file {path}: {repaired_error}"
            ) from original_error
