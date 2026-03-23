from __future__ import annotations

import re
from datetime import datetime
from functools import partial
from pathlib import Path

from PyQt6.QtCore import QByteArray, Qt
from PyQt6.QtGui import QAction, QCloseEvent, QGuiApplication
from PyQt6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QTabWidget,
    QToolBar,
)

from prosys.bootstrap.app_bootstrap import ApplicationContext
from prosys.domain.execution import SimulationSummary
from prosys.domain.project import Project
from prosys.domain.study import StudyDefinition
from prosys.ui.execution_panel import ExecutionPanel
from prosys.ui.map_panel import MapPanel
from prosys.ui.project_home import ProjectHomePanel
from prosys.ui.results_panel import ResultsPanel
from prosys.ui.study_editor import StudyEditorPanel


class MainWindow(QMainWindow):
    LAYOUT_STATE_VERSION = 2

    def __init__(self, context: ApplicationContext, parent=None) -> None:
        super().__init__(parent)
        self.context = context
        self.current_project: Project | None = None

        self.setObjectName("mainWindow")
        self.setWindowTitle("Prosys")
        self.setDockNestingEnabled(True)

        self.project_home = ProjectHomePanel(context.project_service)
        self.study_editor = StudyEditorPanel()
        self.execution_panel = ExecutionPanel()
        self.results_panel = ResultsPanel()
        self.map_panel = MapPanel()
        self.activity_log = QPlainTextEdit()
        self.activity_log.setReadOnly(True)
        self.activity_log.setPlaceholderText("Acoes da interface e execucoes aparecerao aqui.")

        self._build_ui()
        self._build_actions()
        self._build_menus()
        self._build_toolbar()
        self._configure_status_bar()
        self._wire_signals()
        self._apply_professional_style()
        self._prime_engine_summary()
        self._restore_layout_state()
        self.statusBar().showMessage("Ambiente Prosys pronto para configuracao.", 5000)
        self._log_activity("Shell grafica profissional inicializada.")

    def _build_ui(self) -> None:
        self.setCentralWidget(self.map_panel)

        self.project_dock = QDockWidget("Projeto e Navegacao", self)
        self.project_dock.setObjectName("projectDock")
        self.project_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.project_dock.setWidget(self.project_home)

        self.properties_tabs = QTabWidget()
        self.properties_tabs.addTab(self.study_editor, "Dados do Estudo")
        self.properties_tabs.addTab(self.results_panel, "Resumo Tecnico")

        self.properties_dock = QDockWidget("Entrada de Dados", self)
        self.properties_dock.setObjectName("propertiesDock")
        self.properties_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.properties_dock.setWidget(self.properties_tabs)

        self.execution_tabs = QTabWidget()
        self.execution_tabs.addTab(self.execution_panel, "Execucao")
        self.execution_tabs.addTab(self.activity_log, "Atividade")

        self.execution_dock = QDockWidget("Execucao e Resultados", self)
        self.execution_dock.setObjectName("executionDock")
        self.execution_dock.setAllowedAreas(
            Qt.DockWidgetArea.BottomDockWidgetArea | Qt.DockWidgetArea.TopDockWidgetArea
        )
        self.execution_dock.setWidget(self.execution_tabs)

        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.project_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.properties_dock)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.execution_dock)

        self._reset_dock_layout(persist=False)

    def _build_actions(self) -> None:
        self.new_project_action = QAction("Novo Projeto", self)
        self.new_project_action.setShortcut("Ctrl+N")
        self.new_project_action.triggered.connect(self._show_project_workspace)

        self.open_project_action = QAction("Abrir Projeto...", self)
        self.open_project_action.setShortcut("Ctrl+O")
        self.open_project_action.triggered.connect(self._open_project_dialog)

        self.save_study_action = QAction("Salvar Estudo", self)
        self.save_study_action.setShortcut("Ctrl+S")
        self.save_study_action.setEnabled(False)
        self.save_study_action.setToolTip(
            "Persistencia de estudos sera conectada na proxima etapa."
        )

        self.new_study_action = QAction("Novo Estudo", self)
        self.new_study_action.setShortcut("Ctrl+R")
        self.new_study_action.triggered.connect(self._reset_study_editor)

        self.validate_study_action = QAction("Validar Entradas", self)
        self.validate_study_action.triggered.connect(self._validate_current_study)

        self.run_study_action = QAction("Executar Estudo", self)
        self.run_study_action.setShortcut("F5")
        self.run_study_action.triggered.connect(self.study_editor.request_simulation)

        self.restore_layout_action = QAction("Restaurar Layout", self)
        self.restore_layout_action.triggered.connect(self._reset_dock_layout)

        self.exit_action = QAction("Sair", self)
        self.exit_action.triggered.connect(self.close)

        self.about_action = QAction("Sobre o Prosys", self)
        self.about_action.triggered.connect(self._show_about_dialog)

        self.recent_projects_menu = QMenu("Abrir Recente", self)
        self.recent_projects_menu.aboutToShow.connect(self._populate_recent_projects_menu)

    def _build_menus(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("Arquivo")
        file_menu.addAction(self.new_project_action)
        file_menu.addAction(self.open_project_action)
        file_menu.addMenu(self.recent_projects_menu)
        file_menu.addSeparator()
        file_menu.addAction(self.save_study_action)
        file_menu.addSeparator()
        file_menu.addAction(self.exit_action)

        study_menu = menu_bar.addMenu("Estudo")
        study_menu.addAction(self.new_study_action)
        study_menu.addAction(self.validate_study_action)
        study_menu.addSeparator()
        study_menu.addAction(self.run_study_action)

        view_menu = menu_bar.addMenu("Visualizar")
        view_menu.addAction(self.project_dock.toggleViewAction())
        view_menu.addAction(self.properties_dock.toggleViewAction())
        view_menu.addAction(self.execution_dock.toggleViewAction())
        view_menu.addSeparator()
        view_menu.addAction(self.restore_layout_action)

        help_menu = menu_bar.addMenu("Ajuda")
        help_menu.addAction(self.about_action)

    def _build_toolbar(self) -> None:
        self.primary_toolbar = QToolBar("Principal", self)
        self.primary_toolbar.setObjectName("primaryToolbar")
        self.primary_toolbar.setMovable(False)
        self.primary_toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.primary_toolbar)

        self.primary_toolbar.addAction(self.new_project_action)
        self.primary_toolbar.addAction(self.open_project_action)
        self.primary_toolbar.addSeparator()
        self.primary_toolbar.addAction(self.new_study_action)
        self.primary_toolbar.addAction(self.validate_study_action)
        self.primary_toolbar.addAction(self.run_study_action)
        self.primary_toolbar.addSeparator()
        self.primary_toolbar.addAction(self.restore_layout_action)

    def _configure_status_bar(self) -> None:
        self.project_status_label = QLabel("Projeto: nenhum")
        self.study_status_label = QLabel("Estudo: Estudo Inicial")
        self.engine_status_label = QLabel("Motor: -")
        self.state_status_label = QLabel("Status: pronto")

        for label in (
            self.project_status_label,
            self.study_status_label,
            self.engine_status_label,
            self.state_status_label,
        ):
            label.setContentsMargins(8, 0, 8, 0)
            self.statusBar().addPermanentWidget(label)

    def _wire_signals(self) -> None:
        self.project_home.project_loaded.connect(self._on_project_loaded)
        self.study_editor.simulate_requested.connect(self._on_simulate_requested)
        self.study_editor.study_name_changed.connect(self._update_study_status)
        self.study_editor.map_context_changed.connect(self.map_panel.set_editor_context)
        self.study_editor.map_coordinate_pick_requested.connect(self._on_map_pick_requested)
        self.map_panel.coordinate_picked.connect(self._on_map_coordinate_picked)
        self.map_panel.set_editor_context(self.study_editor.build_map_context())

    def _apply_professional_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #f3f5f7;
                color: #1f2933;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QMenuBar, QMenu, QToolBar, QStatusBar {
                background: #ffffff;
            }
            QMenuBar {
                border-bottom: 1px solid #ccd5df;
            }
            QMenuBar::item {
                padding: 6px 10px;
                background: transparent;
            }
            QMenuBar::item:selected,
            QMenu::item:selected,
            QTabBar::tab:selected {
                background: #e8eff6;
            }
            QToolBar {
                border-bottom: 1px solid #ccd5df;
                spacing: 6px;
                padding: 4px 6px;
            }
            QStatusBar {
                border-top: 1px solid #ccd5df;
            }
            QDockWidget::title {
                background: #edf2f7;
                color: #16324a;
                border: 1px solid #ccd5df;
                padding: 7px 10px;
                font-weight: 600;
            }
            QTabWidget::pane,
            QLineEdit,
            QTextEdit,
            QPlainTextEdit,
            QComboBox,
            QDoubleSpinBox,
            QListWidget {
                background: #ffffff;
                border: 1px solid #c9d3de;
                border-radius: 4px;
            }
            QTabBar::tab {
                background: #eef2f6;
                border: 1px solid #c9d3de;
                padding: 8px 12px;
                margin-right: 2px;
                min-width: 96px;
            }
            QGroupBox {
                background: #ffffff;
                border: 1px solid #d6dee7;
                border-radius: 6px;
                margin-top: 16px;
                font-weight: 600;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
                color: #2b4a62;
            }
            QPushButton {
                background: #ffffff;
                border: 1px solid #b7c4d2;
                border-radius: 4px;
                padding: 7px 12px;
            }
            QPushButton:hover {
                background: #f0f5fa;
            }
            QPushButton:pressed {
                background: #e3ebf4;
            }
            QLabel#panelTitle {
                font-size: 13pt;
                font-weight: 600;
                color: #15324a;
            }
            QLabel#panelSubtitle {
                color: #5a6b7d;
                line-height: 1.2;
            }
            """
        )

    def _prime_engine_summary(self) -> None:
        capabilities = self.context.execution_service.engine_capabilities()
        self.execution_panel.set_engine_capabilities(capabilities)
        self.results_panel.set_engine_capabilities(capabilities)
        self.engine_status_label.setText(f"Motor: {capabilities.engine_name}")
        self._log_activity(
            f"Motor selecionado: {capabilities.engine_name} {capabilities.engine_version}."
        )

    def _restore_layout_state(self) -> None:
        self._apply_default_window_geometry()

        layout_version = int(self.context.settings_store.get("main_window_layout_version", 0))
        state_encoded = self.context.settings_store.get("main_window_state", "")

        if layout_version != self.LAYOUT_STATE_VERSION:
            self._reset_dock_layout(persist=False)
            return

        restored = False
        if state_encoded:
            restored = self.restoreState(QByteArray.fromBase64(state_encoded.encode("ascii")), 1)
        if not restored:
            self._reset_dock_layout(persist=False)

    def _save_layout_state(self) -> None:
        geometry = bytes(self.saveGeometry().toBase64()).decode("ascii")
        state = bytes(self.saveState(1).toBase64()).decode("ascii")
        self.context.settings_store.set("main_window_geometry", geometry)
        self.context.settings_store.set("main_window_state", state)
        self.context.settings_store.set("main_window_layout_version", self.LAYOUT_STATE_VERSION)

    def _apply_default_window_geometry(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            self.resize(1560, 940)
            return

        available = screen.availableGeometry()
        width = min(max(600, available.width() - 20), max(600, min(1560, available.width() - 70)))
        height = min(
            max(520, available.height() - 20),
            max(520, min(940, available.height() - 90)),
        )
        self.resize(width, height)
        self.move(available.left() + 20, available.top() + 20)

    def _reset_dock_layout(self, checked: bool = False, *, persist: bool = True) -> None:
        del checked
        self.removeDockWidget(self.project_dock)
        self.removeDockWidget(self.properties_dock)
        self.removeDockWidget(self.execution_dock)

        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.project_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.properties_dock)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.execution_dock)

        self.project_dock.show()
        self.properties_dock.show()
        self.execution_dock.show()

        self.resizeDocks(
            [self.project_dock, self.properties_dock],
            [320, 430],
            Qt.Orientation.Horizontal,
        )
        self.resizeDocks([self.execution_dock], [280], Qt.Orientation.Vertical)

        if persist:
            self._save_layout_state()
        self.statusBar().showMessage("Layout restaurado.", 3000)
        self._log_activity("Layout padrao da janela restaurado.")

    def _show_project_workspace(self) -> None:
        self.project_dock.show()
        self.project_dock.raise_()
        self.project_home.reset_project_form()
        self.statusBar().showMessage("Painel de projeto pronto para criacao.", 4000)
        self._log_activity("Painel de projeto reposicionado para criacao de novo projeto.")

    def _open_project_dialog(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "Selecionar projeto Prosys",
            str(self.context.project_service.default_project_parent()),
        )
        if not selected:
            return
        self.project_home.load_project_directory(Path(selected))

    def _populate_recent_projects_menu(self) -> None:
        self.recent_projects_menu.clear()
        recent_projects = self.context.project_service.recent_projects()
        if not recent_projects:
            empty_action = self.recent_projects_menu.addAction("Nenhum projeto recente")
            empty_action.setEnabled(False)
            return

        for project_path in recent_projects:
            action = self.recent_projects_menu.addAction(str(project_path))
            action.triggered.connect(
                partial(self.project_home.load_project_directory, project_path)
            )

    def _reset_study_editor(self) -> None:
        self.properties_dock.show()
        self.properties_tabs.setCurrentWidget(self.study_editor)
        self.study_editor.reset_form()
        self.state_status_label.setText("Status: estudo redefinido")
        self.statusBar().showMessage("Editor de estudo redefinido.", 4000)
        self._log_activity("Formulario de estudo restaurado para os valores padrao.")

    def _validate_current_study(self) -> None:
        try:
            study = self.study_editor.validate_study()
        except Exception as exc:
            QMessageBox.critical(self, "Validacao falhou", str(exc))
            self.state_status_label.setText("Status: validacao falhou")
            self._log_activity(f"Falha na validacao do estudo: {exc}")
            return

        QMessageBox.information(
            self,
            "Entradas validadas",
            f"O estudo '{study.name}' esta pronto para execucao.",
        )
        self.state_status_label.setText("Status: estudo validado")
        self.statusBar().showMessage(f"Estudo validado: {study.name}", 4000)
        self._log_activity(f"Entradas validadas para o estudo '{study.name}'.")

    def _show_about_dialog(self) -> None:
        QMessageBox.about(
            self,
            "Sobre o Prosys",
            "Prosys\n\n"
            "Shell grafica profissional para estudos RF com evolucao planejada "
            "para interoperabilidade com motores nativos e backends estilo SPLAT.",
        )

    def _update_study_status(self, study_name: str) -> None:
        self.study_status_label.setText(f"Estudo: {study_name or 'Sem nome'}")

    def _on_map_pick_requested(self, role: str) -> None:
        self.map_panel.request_coordinate_pick(role)
        role_name = "transmissor" if role == "tx" else "receptor"
        self.statusBar().showMessage(
            f"Captura no mapa ativa para o {role_name}.",
            5000,
        )
        self._log_activity(f"Captura de coordenadas ativada para o {role_name}.")

    def _on_map_coordinate_picked(self, role: str, latitude: float, longitude: float) -> None:
        self.study_editor.apply_map_coordinates(role, latitude, longitude)
        self.properties_tabs.setCurrentWidget(self.study_editor)
        role_name = "TX" if role == "tx" else "RX"
        self.statusBar().showMessage(
            f"{role_name} atualizado para {latitude:.6f}, {longitude:.6f}.",
            5000,
        )
        self._log_activity(
            f"Coordenadas aplicadas ao {role_name}: {latitude:.6f}, {longitude:.6f}."
        )

    def _on_project_loaded(self, project: Project) -> None:
        self.current_project = project
        self.results_panel.set_project(project)
        self.map_panel.set_project(project)
        self.project_home.refresh_recent_projects()
        self.project_status_label.setText(f"Projeto: {project.name}")
        self.state_status_label.setText("Status: projeto carregado")
        self.statusBar().showMessage(f"Projeto ativo: {project.name}", 5000)
        self._log_activity(f"Projeto carregado: {project.name} ({project.root_dir}).")

    def _on_simulate_requested(self, study: StudyDefinition) -> None:
        self.execution_panel.set_simulation_plan(self.context.execution_service.preview_plan(study))
        self.state_status_label.setText("Status: simulando")
        self.statusBar().showMessage(f"Executando simulacao: {study.name}", 3000)
        self._log_activity(f"Simulacao iniciada para o estudo '{study.name}'.")

        output_dir = self._resolve_output_directory(study)
        summary = self.context.execution_service.simulate(study, output_dir=output_dir)
        self._publish_simulation(summary, study)

        self.state_status_label.setText("Status: simulacao concluida")
        self.statusBar().showMessage(f"Simulacao concluida: {study.name}", 5000)
        self._log_activity(
            f"Simulacao concluida para o estudo '{study.name}'. Saidas em {output_dir}."
        )

    def _publish_simulation(self, summary: SimulationSummary, study: StudyDefinition) -> None:
        self.execution_panel.set_simulation_result(summary)
        self.results_panel.set_simulation_summary(summary)
        self.map_panel.set_study(study)
        self.map_panel.set_simulation_summary(summary)
        self.properties_tabs.setCurrentWidget(self.results_panel)
        self.execution_tabs.setCurrentWidget(self.execution_panel)
        self.study_status_label.setText(f"Estudo: {study.name}")

    def _log_activity(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.activity_log.appendPlainText(f"[{timestamp}] {message}")

    def _resolve_output_directory(self, study: StudyDefinition) -> Path:
        if self.current_project is not None:
            return self.context.workspace_manager.create_run_workspace(
                self.current_project,
                study.name,
            )

        scratch_root = self.context.app_paths.user_data_dir / "scratch-runs"
        scratch_root.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", study.name.strip().lower()).strip("-") or "study"
        output_dir = scratch_root / f"{timestamp}-{slug}"
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    def closeEvent(self, event: QCloseEvent) -> None:
        self._save_layout_state()
        super().closeEvent(event)
