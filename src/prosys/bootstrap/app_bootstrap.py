from __future__ import annotations

from dataclasses import dataclass

from prosys.config import AppPaths, build_app_paths
from prosys.engine.native_engine import NativePropagationEngine
from prosys.infrastructure.path_manager import PathManager
from prosys.infrastructure.settings_store import SettingsStore
from prosys.infrastructure.workspace_manager import WorkspaceManager
from prosys.logging_config import configure_logging
from prosys.services.execution_service import ExecutionService
from prosys.services.project_service import ProjectService


@dataclass(slots=True)
class ApplicationContext:
    app_paths: AppPaths
    settings_store: SettingsStore
    path_manager: PathManager
    workspace_manager: WorkspaceManager
    project_service: ProjectService
    execution_service: ExecutionService


def build_application_context() -> ApplicationContext:
    app_paths = build_app_paths()
    configure_logging(app_paths)

    settings_store = SettingsStore(app_paths.settings_file)
    path_manager = PathManager(app_paths)
    workspace_manager = WorkspaceManager()
    propagation_engine = NativePropagationEngine()
    project_service = ProjectService(
        settings_store=settings_store,
        workspace_manager=workspace_manager,
        path_manager=path_manager,
    )
    execution_service = ExecutionService(
        engine=propagation_engine,
    )

    return ApplicationContext(
        app_paths=app_paths,
        settings_store=settings_store,
        path_manager=path_manager,
        workspace_manager=workspace_manager,
        project_service=project_service,
        execution_service=execution_service,
    )
