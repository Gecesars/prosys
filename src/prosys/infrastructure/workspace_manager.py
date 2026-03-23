from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from prosys.domain.project import Project


def _slugify(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return normalized or "project"


@dataclass(slots=True)
class ProjectWorkspace:
    project_dir: Path
    metadata_dir: Path
    studies_dir: Path
    runs_dir: Path
    exports_dir: Path


class WorkspaceManager:
    def initialize_project_workspace(self, project_dir: Path) -> ProjectWorkspace:
        project_dir = Path(project_dir)
        metadata_dir = project_dir / ".prosys"
        studies_dir = project_dir / "studies"
        runs_dir = project_dir / "runs"
        exports_dir = project_dir / "exports"

        for directory in (project_dir, metadata_dir, studies_dir, runs_dir, exports_dir):
            directory.mkdir(parents=True, exist_ok=True)

        return ProjectWorkspace(
            project_dir=project_dir,
            metadata_dir=metadata_dir,
            studies_dir=studies_dir,
            runs_dir=runs_dir,
            exports_dir=exports_dir,
        )

    def write_project_metadata(self, project: Project) -> Path:
        workspace = self.initialize_project_workspace(project.root_dir)
        metadata_file = workspace.metadata_dir / "project.json"
        metadata_file.write_text(
            json.dumps(project.to_dict(), indent=2, ensure_ascii=True),
            encoding="utf-8",
        )
        return metadata_file

    def create_run_workspace(self, project: Project, study_name: str) -> Path:
        workspace = self.initialize_project_workspace(project.root_dir)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = workspace.runs_dir / f"{timestamp}-{_slugify(study_name)}"
        run_dir.mkdir(parents=True, exist_ok=True)
        return run_dir
