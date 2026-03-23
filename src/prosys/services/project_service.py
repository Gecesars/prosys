from __future__ import annotations

import json
import re
from pathlib import Path

from prosys.domain.project import Project
from prosys.infrastructure.path_manager import PathManager
from prosys.infrastructure.settings_store import SettingsStore
from prosys.infrastructure.workspace_manager import WorkspaceManager


def _slugify(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return normalized or "project"


class ProjectService:
    def __init__(
        self,
        settings_store: SettingsStore,
        workspace_manager: WorkspaceManager,
        path_manager: PathManager,
    ) -> None:
        self.settings_store = settings_store
        self.workspace_manager = workspace_manager
        self.path_manager = path_manager

    def default_project_parent(self) -> Path:
        last_parent = self.settings_store.get("last_project_parent", "")
        if last_parent:
            return Path(last_parent)
        return self.path_manager.default_project_parent()

    def create_project(
        self,
        name: str,
        description: str,
        parent_directory: Path | None = None,
    ) -> Project:
        parent_directory = Path(parent_directory or self.default_project_parent())
        parent_directory.mkdir(parents=True, exist_ok=True)
        project_dir = parent_directory / _slugify(name)

        metadata_file = project_dir / ".prosys" / "project.json"
        if metadata_file.exists():
            raise ValueError(f"Project already exists at {project_dir}")
        if project_dir.exists() and any(project_dir.iterdir()):
            raise ValueError(f"Target directory is not empty: {project_dir}")

        project = Project(name=name, description=description, root_dir=project_dir)
        self.workspace_manager.write_project_metadata(project)
        self.settings_store.record_recent_project(project_dir)
        self.settings_store.set("last_project_parent", str(parent_directory))
        return project

    def load_project(self, project_dir: Path) -> Project:
        project_dir = Path(project_dir)
        metadata_file = project_dir / ".prosys" / "project.json"
        if not metadata_file.exists():
            raise FileNotFoundError(f"Project metadata not found: {metadata_file}")

        data = json.loads(metadata_file.read_text(encoding="utf-8"))
        project = Project.from_dict(data)
        self.settings_store.record_recent_project(project_dir)
        self.settings_store.set("last_project_parent", str(project_dir.parent))
        return project

    def recent_projects(self) -> list[Path]:
        valid_paths: list[Path] = []
        for candidate in self.settings_store.recent_projects():
            if (candidate / ".prosys" / "project.json").exists():
                valid_paths.append(candidate)
        return valid_paths
