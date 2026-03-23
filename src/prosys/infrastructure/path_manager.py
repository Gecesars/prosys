from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from prosys.config import AppPaths


@dataclass(slots=True)
class PathManager:
    app_paths: AppPaths

    def default_project_parent(self) -> Path:
        documents_dir = Path.home() / "Documents" / "ProsysProjects"
        documents_dir.mkdir(parents=True, exist_ok=True)
        return documents_dir
