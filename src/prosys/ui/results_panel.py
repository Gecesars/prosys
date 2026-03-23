from __future__ import annotations

from PyQt6.QtWidgets import QGroupBox, QPlainTextEdit, QVBoxLayout, QWidget

from prosys.domain.execution import EngineCapabilities, SimulationSummary
from prosys.domain.project import Project


class ResultsPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.summary_text = QPlainTextEdit()
        self.summary_text.setReadOnly(True)
        self.current_project: Project | None = None
        self.current_capabilities: EngineCapabilities | None = None
        self.current_summary: SimulationSummary | None = None

        root_layout = QVBoxLayout(self)
        group = QGroupBox("Resumo")
        group_layout = QVBoxLayout(group)
        group_layout.addWidget(self.summary_text)
        root_layout.addWidget(group)
        self._refresh()

    def set_project(self, project: Project | None) -> None:
        self.current_project = project
        self._refresh()

    def set_engine_capabilities(self, capabilities: EngineCapabilities | None) -> None:
        self.current_capabilities = capabilities
        self._refresh()

    def set_simulation_summary(self, summary: SimulationSummary | None) -> None:
        self.current_summary = summary
        self._refresh()

    def _refresh(self) -> None:
        lines = ["Estado atual do scaffold", ""]
        if self.current_project is None:
            lines.append("Projeto: nenhum aberto")
        else:
            lines.extend(
                [
                    f"Projeto: {self.current_project.name}",
                    f"Diretorio: {self.current_project.root_dir}",
                    f"Criado em: {self.current_project.created_at}",
                ]
            )

        lines.append("")
        if self.current_capabilities is None:
            lines.append("Motor: nao inicializado")
        else:
            lines.extend(
                [
                    f"Motor: {self.current_capabilities.engine_name}",
                    f"Versao: {self.current_capabilities.engine_version}",
                    f"Terreno real: {'sim' if self.current_capabilities.supports_terrain else 'nao'}",
                ]
            )

        lines.append("")
        if self.current_summary is None:
            lines.append("Simulacao: ainda nao executada")
        else:
            lines.extend(
                [
                    f"Ultima simulacao: {self.current_summary.study_name}",
                    f"Modo: {self.current_summary.mode}",
                    f"Perda: {self.current_summary.path_loss_db:.2f} dB" if self.current_summary.path_loss_db is not None else "Perda: -",
                ]
            )
        self.summary_text.setPlainText("\n".join(lines))

