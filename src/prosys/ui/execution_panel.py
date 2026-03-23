from __future__ import annotations

from PyQt6.QtWidgets import QGroupBox, QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from prosys.domain.execution import EngineCapabilities, SimulationSummary


class ExecutionPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine_text = QPlainTextEdit()
        self.engine_text.setReadOnly(True)
        self.plan_text = QPlainTextEdit()
        self.plan_text.setReadOnly(True)
        self.result_text = QPlainTextEdit()
        self.result_text.setReadOnly(True)

        root_layout = QVBoxLayout(self)

        engine_group = QGroupBox("Motor nativo")
        engine_layout = QVBoxLayout(engine_group)
        engine_layout.addWidget(self.engine_text)

        plan_group = QGroupBox("Plano da simulacao")
        plan_layout = QVBoxLayout(plan_group)
        plan_layout.addWidget(self.plan_text)

        result_group = QGroupBox("Resultado tecnico")
        result_layout = QVBoxLayout(result_group)
        result_layout.addWidget(QLabel("Resumo inicial calculado pelo motor proprio"))
        result_layout.addWidget(self.result_text)

        root_layout.addWidget(engine_group)
        root_layout.addWidget(plan_group)
        root_layout.addWidget(result_group)

    def set_engine_capabilities(self, capabilities: EngineCapabilities) -> None:
        lines = [
            f"Motor: {capabilities.engine_name}",
            f"Versao: {capabilities.engine_version}",
            f"Disponivel: {'sim' if capabilities.available else 'nao'}",
            f"Espaco livre: {'sim' if capabilities.supports_free_space else 'nao'}",
            f"Linha de visada: {'sim' if capabilities.supports_line_of_sight else 'nao'}",
            f"Terreno real: {'sim' if capabilities.supports_terrain else 'nao'}",
            f"Clutter: {'sim' if capabilities.supports_clutter else 'nao'}",
            f"Lote: {'sim' if capabilities.supports_batch else 'nao'}",
            "",
            f"Diagnostico: {capabilities.diagnostics}",
        ]
        self.engine_text.setPlainText("\n".join(lines))

    def set_simulation_plan(self, plan_text: str) -> None:
        self.plan_text.setPlainText(plan_text)

    def set_simulation_result(self, summary: SimulationSummary) -> None:
        rx_power = (
            "-"
            if summary.received_power_dbm is None
            else f"{summary.received_power_dbm:.2f} dBm"
        )
        los = "-"
        if summary.line_of_sight_available is not None:
            los = "sim" if summary.line_of_sight_available else "nao"
        lines = [
            f"Estudo: {summary.study_name}",
            f"Modo: {summary.mode}",
            f"Motor: {summary.engine_name}",
            (
                f"Distancia: {summary.distance_km:.3f} km"
                if summary.distance_km is not None
                else "Distancia: -"
            ),
            (
                f"Horizonte: {summary.horizon_km:.3f} km"
                if summary.horizon_km is not None
                else "Horizonte: -"
            ),
            (
                f"Perda: {summary.path_loss_db:.2f} dB"
                if summary.path_loss_db is not None
                else "Perda: -"
            ),
            f"Potencia recebida: {rx_power}",
            f"Linha de visada: {los}",
            "",
            summary.notes,
        ]
        details = summary.details
        if "coverage_metric_label" in details:
            lines.extend(
                [
                    "",
                    f"Metrica raster: {details['coverage_metric_label']}",
                    f"Grade raster: {details.get('coverage_grid_size', '-')}",
                    (
                        "Faixa raster: "
                        f"{float(details['coverage_minimum_value']):.2f} a "
                        f"{float(details['coverage_maximum_value']):.2f}"
                    ),
                ]
            )
        if "coverage_preview_path" in details:
            lines.append(f"Preview raster: {details['coverage_preview_path']}")
        if "profile_clearance_m" in details:
            lines.extend(
                [
                    "",
                    (
                        "Clearance minimo do perfil: "
                        f"{float(details['profile_clearance_m']):.2f} m"
                    ),
                ]
            )
        if "profile_plot_path" in details:
            lines.append(f"Grafico de perfil: {details['profile_plot_path']}")
        self.result_text.setPlainText("\n".join(lines))
