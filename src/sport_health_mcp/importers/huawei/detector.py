from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class HuaweiExportLayout:
    root: Path
    motion_files: tuple[Path, ...]
    health_files: tuple[Path, ...]
    sample_files: tuple[Path, ...]
    minute_files: tuple[Path, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "root": str(self.root),
            "motion_files": len(self.motion_files),
            "health_files": len(self.health_files),
            "sample_files": len(self.sample_files),
            "minute_files": len(self.minute_files),
        }


def _json_files(directory: Path) -> tuple[Path, ...]:
    if not directory.is_dir():
        return ()
    return tuple(sorted(path for path in directory.glob("*.json") if path.stat().st_size > 2))


def detect_export(root: str | Path) -> HuaweiExportLayout:
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise FileNotFoundError(f"Huawei export directory does not exist: {root_path}")

    layout = HuaweiExportLayout(
        root=root_path,
        motion_files=_json_files(root_path / "Motion path detail data & description"),
        health_files=_json_files(root_path / "Health detail data & description"),
        sample_files=_json_files(root_path / "Sample sequence data & description"),
        minute_files=_json_files(root_path / "Sport per minute merged data & description"),
    )
    if not layout.motion_files:
        raise ValueError(f"No motion path JSON data found under {root_path}")
    return layout
