from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass(slots=True)
class Project:
    name: str
    description: str
    root_dir: Path
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.root_dir = Path(self.root_dir)
        self.name = self.name.strip()
        self.description = self.description.strip()
        if not self.name:
            raise ValueError("Project name cannot be empty.")

    @property
    def metadata_dir(self) -> Path:
        return self.root_dir / ".prosys"

    @property
    def metadata_file(self) -> Path:
        return self.metadata_dir / "project.json"

    def to_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "description": self.description,
            "root_dir": str(self.root_dir),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> "Project":
        return cls(
            name=data["name"],
            description=data.get("description", ""),
            root_dir=Path(data["root_dir"]),
            created_at=data.get("created_at", utc_now_iso()),
            updated_at=data.get("updated_at", utc_now_iso()),
        )

