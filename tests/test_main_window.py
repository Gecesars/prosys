import os
from pathlib import Path

os.environ.setdefault("PROSYS_PLAIN_MAP", "1")

from prosys.bootstrap.app_bootstrap import ApplicationContext
from prosys.config import AppPaths
from prosys.engine.native_engine import NativePropagationEngine
from prosys.infrastructure.path_manager import PathManager
from prosys.infrastructure.settings_store import SettingsStore
from prosys.infrastructure.workspace_manager import WorkspaceManager
from prosys.services.execution_service import ExecutionService
from prosys.services.project_service import ProjectService
from prosys.ui.main_window import MainWindow


def build_test_paths(tmp_path: Path) -> AppPaths:
    return AppPaths(
        project_root=tmp_path / "repo",
        workspace_root=tmp_path,
        user_config_dir=tmp_path / "config",
        user_data_dir=tmp_path / "data",
        user_log_dir=tmp_path / "logs",
        settings_file=tmp_path / "config" / "settings.json",
    )


def build_test_context(tmp_path: Path) -> tuple[ApplicationContext, SettingsStore]:
    app_paths = build_test_paths(tmp_path)
    settings = SettingsStore(app_paths.settings_file)
    path_manager = PathManager(app_paths)
    workspace_manager = WorkspaceManager()
    project_service = ProjectService(settings, workspace_manager, path_manager)
    execution_service = ExecutionService(NativePropagationEngine())

    return (
        ApplicationContext(
            app_paths=app_paths,
            settings_store=settings,
            path_manager=path_manager,
            workspace_manager=workspace_manager,
            project_service=project_service,
            execution_service=execution_service,
        ),
        settings,
    )


def test_main_window_builds_professional_shell_and_persists_layout(
    qtbot,
    tmp_path: Path,
) -> None:
    context, settings = build_test_context(tmp_path)
    window = MainWindow(context)
    qtbot.addWidget(window)

    window.show()
    qtbot.wait(50)

    menu_titles = [action.text() for action in window.menuBar().actions()]
    assert menu_titles == ["Arquivo", "Estudo", "Visualizar", "Ajuda"]

    dock_titles = {
        window.project_dock.windowTitle(),
        window.properties_dock.windowTitle(),
        window.execution_dock.windowTitle(),
    }
    assert dock_titles == {
        "Projeto e Navegacao",
        "Entrada de Dados",
        "Execucao e Resultados",
    }

    assert window.properties_tabs.tabText(0) == "Dados do Estudo"
    assert window.execution_tabs.tabText(1) == "Atividade"
    assert "Prosys Native Engine" in window.engine_status_label.text()

    window.study_editor.map_coordinate_pick_requested.emit("tx")
    assert window.map_panel._pick_target == "tx"

    window.map_panel.coordinate_picked.emit("tx", -22.9035, -43.2096)
    qtbot.wait(10)

    assert window.study_editor.tx_lat_spin.value() == -22.9035
    assert window.study_editor.tx_lon_spin.value() == -43.2096

    window.close()

    assert settings.get("main_window_geometry") != ""
    assert settings.get("main_window_state") != ""
    assert settings.get("main_window_layout_version") == MainWindow.LAYOUT_STATE_VERSION
