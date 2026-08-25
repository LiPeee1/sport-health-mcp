from __future__ import annotations

import os
from pathlib import Path


def resolve_export_dir(explicit: str | None = None) -> str:
    candidate = explicit or os.getenv("SPORT_HEALTH_EXPORT_DIR")
    if candidate:
        return str(Path(candidate).expanduser().resolve())
    exports = sorted(path for path in Path.cwd().glob("HUAWEI_HEALTH_*") if path.is_dir())
    if len(exports) == 1:
        return str(exports[0].resolve())
    if not exports:
        raise RuntimeError(
            "No Huawei export found. Set SPORT_HEALTH_EXPORT_DIR or run from a directory "
            "containing one HUAWEI_HEALTH_* folder."
        )
    raise RuntimeError("Multiple Huawei exports found; set SPORT_HEALTH_EXPORT_DIR explicitly.")
