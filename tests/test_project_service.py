from pathlib import Path

from prosys.config import AppPaths
from prosys.infrastructure.path_manager import PathManager
from prosys.infrastructure.settings_store import SettingsStore
from prosys.infrastructure.workspace_manager import WorkspaceManager
from prosys.services.project_service import ProjectService


def build_test_paths(tmp_path: Path) -> AppPaths:
    return AppPaths(
        project_root=tmp_path / "repo",
        workspace_root=tmp_path,
        user_config_dir=tmp_path / "config",
        user_data_dir=tmp_path / "data",
        user_log_dir=tmp_path / "logs",
        settings_file=tmp_path / "config" / "settings.json",
    )


def test_project_service_creates_project_structure(tmp_path: Path) -> None:
    app_paths = build_test_paths(tmp_path)
    settings = SettingsStore(app_paths.settings_file)
    path_manager = PathManager(app_paths)
    workspace_manager = WorkspaceManager()
    service = ProjectService(settings, workspace_manager, path_manager)

    project = service.create_project("Alpha Link", "Projeto de teste", tmp_path / "projects")

    assert project.root_dir.exists()
    assert (project.root_dir / ".prosys" / "project.json").exists()
    assert (project.root_dir / "runs").exists()
    assert (project.root_dir / "exports").exists()
    assert settings.recent_projects() == [project.root_dir]

