from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QResizeEvent
from PyQt6.QtWidgets import (
    QGroupBox,
    QLabel,
    QPlainTextEdit,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from prosys.domain.execution import EngineCapabilities, SimulationSummary
from prosys.domain.project import Project


class ResultsPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.summary_text = QPlainTextEdit()
        self.summary_text.setReadOnly(True)
        self.preview_label = QLabel("Nenhum artefato gerado.")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(260)
        self.preview_label.setWordWrap(True)
        self.preview_caption = QLabel("A simulacao ainda nao gerou raster ou perfil.")
        self.preview_caption.setWordWrap(True)
        self.current_project: Project | None = None
        self.current_capabilities: EngineCapabilities | None = None
        self.current_summary: SimulationSummary | None = None
        self._preview_pixmap: QPixmap | None = None

        root_layout = QVBoxLayout(self)
        group = QGroupBox("Resultados")
        group_layout = QVBoxLayout(group)

        tabs = QTabWidget()

        summary_tab = QWidget()
        summary_layout = QVBoxLayout(summary_tab)
        summary_layout.addWidget(self.summary_text)

        preview_tab = QWidget()
        preview_layout = QVBoxLayout(preview_tab)
        preview_layout.addWidget(self.preview_label)
        preview_layout.addWidget(self.preview_caption)

        tabs.addTab(summary_tab, "Resumo")
        tabs.addTab(preview_tab, "Preview")

        group_layout.addWidget(tabs)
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

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._refresh_preview_pixmap()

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
                    (
                        "Terreno real: sim"
                        if self.current_capabilities.supports_terrain
                        else "Terreno real: nao"
                    ),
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
                    (
                        f"Perda: {self.current_summary.path_loss_db:.2f} dB"
                        if self.current_summary.path_loss_db is not None
                        else "Perda: -"
                    ),
                ]
            )
            if "coverage_metric_label" in self.current_summary.details:
                lines.append(
                    f"Raster: {self.current_summary.details['coverage_metric_label']}"
                )
            if "profile_clearance_m" in self.current_summary.details:
                lines.append(
                    "Clearance minimo do perfil: "
                    f"{float(self.current_summary.details['profile_clearance_m']):.2f} m"
                )
        self.summary_text.setPlainText("\n".join(lines))
        self._refresh_preview_content()

    def _refresh_preview_content(self) -> None:
        if self.current_summary is None:
            self._preview_pixmap = None
            self.preview_label.setText("Nenhum artefato gerado.")
            self.preview_label.setPixmap(QPixmap())
            self.preview_caption.setText("A simulacao ainda nao gerou raster ou perfil.")
            return

        details = self.current_summary.details
        preview_path: str | None = None
        caption = "Nenhum artefato visual associado."

        if "profile_plot_path" in details:
            preview_path = str(details["profile_plot_path"])
            caption = "Perfil geometrico entre transmissor e receptor."
        elif "coverage_preview_path" in details:
            preview_path = str(details["coverage_preview_path"])
            metric = str(details.get("coverage_metric_label", "valor"))
            caption = f"Mancha raster de cobertura em {metric}."

        if preview_path is None or not Path(preview_path).exists():
            self._preview_pixmap = None
            self.preview_label.setText("Preview indisponivel.")
            self.preview_label.setPixmap(QPixmap())
            self.preview_caption.setText(caption)
            return

        self._preview_pixmap = QPixmap(preview_path)
        self.preview_label.setText("")
        self.preview_caption.setText(f"{caption}\n{preview_path}")
        self._refresh_preview_pixmap()

    def _refresh_preview_pixmap(self) -> None:
        if self._preview_pixmap is None or self._preview_pixmap.isNull():
            return

        available_width = max(240, self.preview_label.width() - 24)
        scaled = self._preview_pixmap.scaledToWidth(
            available_width,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)
