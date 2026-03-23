from __future__ import annotations

from PyQt6.QtWidgets import QMainWindow, QSplitter, QTabWidget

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
    def __init__(self, context: ApplicationContext, parent=None) -> None:
        super().__init__(parent)
        self.context = context
        self.current_project: Project | None = None

        self.setWindowTitle("Prosys")
        self.statusBar().showMessage("Scaffold inicial carregado.")

        self.project_home = ProjectHomePanel(context.project_service)
        self.study_editor = StudyEditorPanel()
        self.execution_panel = ExecutionPanel()
        self.results_panel = ResultsPanel()
        self.map_panel = MapPanel()

        self._build_ui()
        self._wire_signals()
        self._prime_engine_summary()

    def _build_ui(self) -> None:
        editor_tabs = QTabWidget()
        editor_tabs.addTab(self.study_editor, "Estudo")
        editor_tabs.addTab(self.execution_panel, "Simulacao")
        editor_tabs.addTab(self.results_panel, "Resultados")

        splitter = QSplitter()
        splitter.addWidget(self.project_home)
        splitter.addWidget(self.map_panel)
        splitter.addWidget(editor_tabs)
        splitter.setSizes([320, 700, 500])

        self.setCentralWidget(splitter)

    def _wire_signals(self) -> None:
        self.project_home.project_loaded.connect(self._on_project_loaded)
        self.study_editor.simulate_requested.connect(self._on_simulate_requested)

    def _prime_engine_summary(self) -> None:
        capabilities = self.context.execution_service.engine_capabilities()
        self.execution_panel.set_engine_capabilities(capabilities)
        self.results_panel.set_engine_capabilities(capabilities)

    def _on_project_loaded(self, project: Project) -> None:
        self.current_project = project
        self.results_panel.set_project(project)
        self.map_panel.set_project(project)
        self.project_home.refresh_recent_projects()
        self.statusBar().showMessage(f"Projeto ativo: {project.name}")

    def _on_simulate_requested(self, study: StudyDefinition) -> None:
        self.execution_panel.set_simulation_plan(self.context.execution_service.preview_plan(study))
        summary = self.context.execution_service.simulate(study)
        self._publish_simulation(summary, study)
        self.statusBar().showMessage(f"Simulacao concluida: {study.name}")

    def _publish_simulation(self, summary: SimulationSummary, study: StudyDefinition) -> None:
        self.execution_panel.set_simulation_result(summary)
        self.results_panel.set_simulation_summary(summary)
        self.map_panel.set_study(study)
        self.map_panel.set_simulation_summary(summary)
