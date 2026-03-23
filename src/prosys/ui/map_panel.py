from __future__ import annotations

from html import escape

from PyQt6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget

from prosys.domain.execution import SimulationSummary
from prosys.domain.project import Project
from prosys.domain.study import StudyDefinition

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except ImportError:  # pragma: no cover - optional during test environments
    QWebEngineView = None


class MapPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.current_project: Project | None = None
        self.current_study: StudyDefinition | None = None
        self.current_summary: SimulationSummary | None = None

        layout = QVBoxLayout(self)
        if QWebEngineView is None:
            self._fallback = QPlainTextEdit()
            self._fallback.setReadOnly(True)
            self._web_view = None
            layout.addWidget(self._fallback)
        else:
            self._web_view = QWebEngineView()
            self._fallback = None
            layout.addWidget(self._web_view)
        self._render()

    def set_project(self, project: Project | None) -> None:
        self.current_project = project
        self._render()

    def set_study(self, study: StudyDefinition | None) -> None:
        self.current_study = study
        self._render()

    def set_simulation_summary(self, summary: SimulationSummary | None) -> None:
        self.current_summary = summary
        self._render()

    def _render(self) -> None:
        project_name = self.current_project.name if self.current_project is not None else "Nenhum projeto"
        study_name = self.current_study.name if self.current_study is not None else "Nenhum estudo"
        distance = "-"
        if self.current_summary is not None and self.current_summary.distance_km is not None:
            distance = f"{self.current_summary.distance_km:.2f} km"

        html = f"""
        <html>
          <head>
            <style>
              body {{
                font-family: Segoe UI, sans-serif;
                background: linear-gradient(160deg, #f3f6fb 0%, #dde6f3 100%);
                color: #17324d;
                margin: 0;
                padding: 24px;
              }}
              .card {{
                max-width: 760px;
                background: rgba(255, 255, 255, 0.88);
                border: 1px solid #b7c7da;
                border-radius: 16px;
                padding: 20px 24px;
                box-shadow: 0 18px 45px rgba(21, 53, 84, 0.12);
              }}
              h1 {{ margin-top: 0; font-size: 26px; }}
              .label {{ font-size: 12px; text-transform: uppercase; opacity: 0.7; }}
              .value {{ font-size: 18px; margin-bottom: 12px; }}
            </style>
          </head>
          <body>
            <div class="card">
              <h1>Workspace cartografico inicial</h1>
              <div class="label">Projeto ativo</div>
              <div class="value">{escape(project_name)}</div>
              <div class="label">Estudo em foco</div>
              <div class="value">{escape(study_name)}</div>
              <div class="label">Ultima distancia simulada</div>
              <div class="value">{escape(distance)}</div>
              <p>
                Este painel ainda nao desenha camadas geograficas reais.
                No scaffold inicial, ele mostra o contexto do estudo e o
                resultado sintetico do motor nativo.
              </p>
            </div>
          </body>
        </html>
        """

        if self._web_view is not None:
            self._web_view.setHtml(html)
        elif self._fallback is not None:
            self._fallback.setPlainText(
                f"Workspace cartografico inicial\n\nProjeto: {project_name}\nEstudo: {study_name}\nDistancia: {distance}"
            )

