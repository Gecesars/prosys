from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from prosys.domain.propagation import Polarization, PropagationModel, PropagationParameters
from prosys.domain.site import Site
from prosys.domain.study import AltitudeReference, OutputFormat, StudyDefinition, StudyMode


class StudyEditorPanel(QWidget):
    simulate_requested = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Ponto a ponto", StudyMode.POINT_TO_POINT)
        self.mode_combo.addItem("Cobertura", StudyMode.COVERAGE)

        self.model_combo = QComboBox()
        self.model_combo.addItem("Modelo inicial (ITM-like)", PropagationModel.ITM)
        self.model_combo.addItem("Modelo experimental (ITWOM-like)", PropagationModel.ITWOM)

        self.output_combo = QComboBox()
        self.output_combo.addItem("PNG", OutputFormat.PNG)
        self.output_combo.addItem("JPG", OutputFormat.JPG)
        self.output_combo.addItem("GeoTIFF", OutputFormat.GEOTIFF)

        self.polarization_combo = QComboBox()
        self.polarization_combo.addItem("Horizontal", Polarization.HORIZONTAL)
        self.polarization_combo.addItem("Vertical", Polarization.VERTICAL)

        self.study_name_edit = QLineEdit("Estudo Inicial")
        self.output_basename_edit = QLineEdit("coverage_preview")
        self.terrain_dir_edit = QLineEdit()

        self.tx_name_edit = QLineEdit("TX Site")
        self.tx_lat_spin = self._coord_spinbox(-90.0, 90.0, -23.55052)
        self.tx_lon_spin = self._coord_spinbox(-180.0, 180.0, -46.633308)
        self.tx_height_spin = self._positive_spinbox(0.0, 10_000.0, 30.0)

        self.rx_name_edit = QLineEdit("RX Site")
        self.rx_lat_spin = self._coord_spinbox(-90.0, 90.0, -23.561414)
        self.rx_lon_spin = self._coord_spinbox(-180.0, 180.0, -46.65655)
        self.rx_height_spin = self._positive_spinbox(0.0, 10_000.0, 10.0)

        self.frequency_spin = self._positive_spinbox(20.0, 20_000.0, 460.0)
        self.erp_spin = self._positive_spinbox(0.0, 10_000_000.0, 25.0)
        self.coverage_rx_height_spin = self._positive_spinbox(0.0, 10_000.0, 10.0)
        self.coverage_radius_spin = self._positive_spinbox(0.1, 1_000.0, 30.0)

        self.export_visual_checkbox = QCheckBox("Preparar saida visual")
        self.export_visual_checkbox.setChecked(True)
        self.batch_ready_checkbox = QCheckBox("Pronto para lote")
        self.msl_checkbox = QCheckBox("Usar MSL")

        self.receiver_group = QGroupBox("Receptor")

        self._build_ui()
        self.mode_combo.currentIndexChanged.connect(self._update_mode_state)
        self._update_mode_state()

    def _coord_spinbox(self, minimum: float, maximum: float, default: float) -> QDoubleSpinBox:
        spinbox = QDoubleSpinBox()
        spinbox.setRange(minimum, maximum)
        spinbox.setDecimals(6)
        spinbox.setValue(default)
        return spinbox

    def _positive_spinbox(self, minimum: float, maximum: float, default: float) -> QDoubleSpinBox:
        spinbox = QDoubleSpinBox()
        spinbox.setRange(minimum, maximum)
        spinbox.setDecimals(3)
        spinbox.setValue(default)
        return spinbox

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)

        study_group = QGroupBox("Configuracao do estudo")
        study_form = QFormLayout(study_group)
        study_form.addRow("Nome", self.study_name_edit)
        study_form.addRow("Modo", self.mode_combo)
        study_form.addRow("Modelo", self.model_combo)
        study_form.addRow("Polarizacao", self.polarization_combo)
        study_form.addRow("Formato alvo", self.output_combo)
        study_form.addRow("Saida base", self.output_basename_edit)

        terrain_row = QHBoxLayout()
        terrain_browse = QPushButton("Selecionar DEM")
        terrain_browse.clicked.connect(self._choose_terrain_directory)
        terrain_row.addWidget(self.terrain_dir_edit)
        terrain_row.addWidget(terrain_browse)
        study_form.addRow("Fonte DEM futura", terrain_row)

        tx_group = QGroupBox("Transmissor")
        tx_form = QFormLayout(tx_group)
        tx_form.addRow("Nome", self.tx_name_edit)
        tx_form.addRow("Latitude", self.tx_lat_spin)
        tx_form.addRow("Longitude", self.tx_lon_spin)
        tx_form.addRow("Altura antena (m)", self.tx_height_spin)

        rx_form = QFormLayout(self.receiver_group)
        rx_form.addRow("Nome", self.rx_name_edit)
        rx_form.addRow("Latitude", self.rx_lat_spin)
        rx_form.addRow("Longitude", self.rx_lon_spin)
        rx_form.addRow("Altura antena (m)", self.rx_height_spin)

        propagation_group = QGroupBox("Parametros")
        propagation_form = QFormLayout(propagation_group)
        propagation_form.addRow("Frequencia (MHz)", self.frequency_spin)
        propagation_form.addRow("ERP (W)", self.erp_spin)
        propagation_form.addRow("Altura RX cobertura (m)", self.coverage_rx_height_spin)
        propagation_form.addRow("Raio cobertura (km)", self.coverage_radius_spin)

        toggles = QGridLayout()
        toggles.addWidget(self.export_visual_checkbox, 0, 0)
        toggles.addWidget(self.batch_ready_checkbox, 0, 1)
        toggles.addWidget(self.msl_checkbox, 1, 0)
        propagation_form.addRow("", toggles)

        simulate_button = QPushButton("Simular estudo")
        simulate_button.clicked.connect(self._emit_simulation)

        root_layout.addWidget(study_group)
        root_layout.addWidget(tx_group)
        root_layout.addWidget(self.receiver_group)
        root_layout.addWidget(propagation_group)
        root_layout.addWidget(simulate_button)
        root_layout.addStretch(1)

    def _choose_terrain_directory(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "Selecionar diretorio DEM", self.terrain_dir_edit.text())
        if selected:
            self.terrain_dir_edit.setText(selected)

    def _update_mode_state(self) -> None:
        is_point_to_point = self.mode_combo.currentData() is StudyMode.POINT_TO_POINT
        self.receiver_group.setEnabled(is_point_to_point)

    def build_study_definition(self) -> StudyDefinition:
        transmitter = Site(
            name=self.tx_name_edit.text(),
            latitude_deg=self.tx_lat_spin.value(),
            longitude_deg=self.tx_lon_spin.value(),
            antenna_height_m=self.tx_height_spin.value(),
        )
        receiver = None
        if self.mode_combo.currentData() is StudyMode.POINT_TO_POINT:
            receiver = Site(
                name=self.rx_name_edit.text(),
                latitude_deg=self.rx_lat_spin.value(),
                longitude_deg=self.rx_lon_spin.value(),
                antenna_height_m=self.rx_height_spin.value(),
            )

        propagation = PropagationParameters(
            frequency_mhz=self.frequency_spin.value(),
            erp_watts=self.erp_spin.value(),
            model=self.model_combo.currentData(),
            polarization=self.polarization_combo.currentData(),
        )

        terrain_directory = self.terrain_dir_edit.text().strip()
        return StudyDefinition(
            name=self.study_name_edit.text(),
            transmitter=transmitter,
            receiver=receiver,
            propagation=propagation,
            mode=self.mode_combo.currentData(),
            coverage_rx_height_m=self.coverage_rx_height_spin.value(),
            coverage_radius_km=self.coverage_radius_spin.value(),
            output_basename=self.output_basename_edit.text(),
            output_format=self.output_combo.currentData(),
            generate_kml=self.export_visual_checkbox.isChecked(),
            generate_kmz=False,
            use_single_thread=False,
            altitude_reference=AltitudeReference.MSL if self.msl_checkbox.isChecked() else AltitudeReference.AGL,
            terrain_directory=Path(terrain_directory) if terrain_directory else None,
        )

    def _emit_simulation(self) -> None:
        try:
            study = self.build_study_definition()
        except Exception as exc:
            QMessageBox.critical(self, "Configuracao invalida", str(exc))
            return
        self.simulate_requested.emit(study)

