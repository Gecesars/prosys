from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from prosys.domain.propagation import Polarization, PropagationModel, PropagationParameters
from prosys.domain.site import Site
from prosys.domain.study import (
    AltitudeReference,
    CoverageValueMode,
    OutputFormat,
    StudyDefinition,
    StudyMode,
)


class StudyEditorPanel(QWidget):
    simulate_requested = pyqtSignal(object)
    study_name_changed = pyqtSignal(str)
    map_coordinate_pick_requested = pyqtSignal(str)
    map_context_changed = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Ponto a ponto", StudyMode.POINT_TO_POINT)
        self.mode_combo.addItem("Cobertura", StudyMode.COVERAGE)

        self.model_combo = QComboBox()
        self.model_combo.addItem("Longley-Rice / ITM", PropagationModel.ITM)
        self.model_combo.addItem("ITWOM", PropagationModel.ITWOM)

        self.output_combo = QComboBox()
        self.output_combo.addItem("PNG", OutputFormat.PNG)
        self.output_combo.addItem("JPG", OutputFormat.JPG)
        self.output_combo.addItem("GeoTIFF", OutputFormat.GEOTIFF)

        self.coverage_value_combo = QComboBox()
        self.coverage_value_combo.addItem("dBm", CoverageValueMode.DBM)
        self.coverage_value_combo.addItem("dBuV/m", CoverageValueMode.DBUV_M)

        self.polarization_combo = QComboBox()
        self.polarization_combo.addItem("Horizontal", Polarization.HORIZONTAL)
        self.polarization_combo.addItem("Vertical", Polarization.VERTICAL)

        self.radio_climate_combo = QComboBox()
        self.radio_climate_combo.addItem("1 - Equatorial", 1)
        self.radio_climate_combo.addItem("2 - Continental subtropical", 2)
        self.radio_climate_combo.addItem("3 - Maritimo subtropical", 3)
        self.radio_climate_combo.addItem("4 - Deserto", 4)
        self.radio_climate_combo.addItem("5 - Continental temperado", 5)
        self.radio_climate_combo.addItem("6 - Maritimo temperado terrestre", 6)
        self.radio_climate_combo.addItem("7 - Maritimo temperado maritimo", 7)

        self.study_name_edit = QLineEdit()
        self.output_basename_edit = QLineEdit()
        self.terrain_dir_edit = QLineEdit()

        self.tx_name_edit = QLineEdit()
        self.tx_lat_spin = self._coord_spinbox(-90.0, 90.0, -23.55052)
        self.tx_lon_spin = self._coord_spinbox(-180.0, 180.0, -46.633308)
        self.tx_height_spin = self._positive_spinbox(0.0, 10_000.0, 30.0)

        self.rx_name_edit = QLineEdit()
        self.rx_lat_spin = self._coord_spinbox(-90.0, 90.0, -23.561414)
        self.rx_lon_spin = self._coord_spinbox(-180.0, 180.0, -46.65655)
        self.rx_height_spin = self._positive_spinbox(0.0, 10_000.0, 10.0)

        self.frequency_spin = self._positive_spinbox(20.0, 20_000.0, 460.0)
        self.erp_spin = self._positive_spinbox(0.0, 10_000_000.0, 25.0)
        self.coverage_rx_height_spin = self._positive_spinbox(0.0, 10_000.0, 10.0)
        self.coverage_radius_spin = self._positive_spinbox(0.1, 1_000.0, 30.0)
        self.earth_dielectric_spin = self._positive_spinbox(1.0, 100.0, 15.0)
        self.ground_conductivity_spin = self._positive_spinbox(0.0001, 10.0, 0.005, decimals=4)
        self.atmospheric_bending_spin = self._positive_spinbox(1.0, 500.0, 301.0)
        self.fraction_of_situations_spin = self._ratio_spinbox(0.5)
        self.fraction_of_time_spin = self._ratio_spinbox(0.5)

        self.generate_kml_checkbox = QCheckBox("Gerar KML")
        self.generate_kml_checkbox.setChecked(True)
        self.generate_kmz_checkbox = QCheckBox("Gerar KMZ")
        self.single_thread_checkbox = QCheckBox("Usar thread unica")
        self.msl_checkbox = QCheckBox("Altitudes em MSL")

        self.receiver_group = QGroupBox("Receptor")
        self.coverage_group = QGroupBox("Cobertura")

        self._build_ui()
        self.reset_form()

        self.mode_combo.currentIndexChanged.connect(self._update_mode_state)
        self.study_name_edit.textChanged.connect(self.study_name_changed.emit)
        self.study_name_edit.textChanged.connect(self._emit_map_context)
        self.tx_name_edit.textChanged.connect(self._emit_map_context)
        self.rx_name_edit.textChanged.connect(self._emit_map_context)
        self.tx_lat_spin.valueChanged.connect(self._emit_map_context)
        self.tx_lon_spin.valueChanged.connect(self._emit_map_context)
        self.rx_lat_spin.valueChanged.connect(self._emit_map_context)
        self.rx_lon_spin.valueChanged.connect(self._emit_map_context)
        self._update_mode_state()

    def _coord_spinbox(self, minimum: float, maximum: float, default: float) -> QDoubleSpinBox:
        spinbox = QDoubleSpinBox()
        spinbox.setRange(minimum, maximum)
        spinbox.setDecimals(6)
        spinbox.setValue(default)
        return spinbox

    def _positive_spinbox(
        self,
        minimum: float,
        maximum: float,
        default: float,
        *,
        decimals: int = 3,
    ) -> QDoubleSpinBox:
        spinbox = QDoubleSpinBox()
        spinbox.setRange(minimum, maximum)
        spinbox.setDecimals(decimals)
        spinbox.setValue(default)
        return spinbox

    def _ratio_spinbox(self, default: float) -> QDoubleSpinBox:
        spinbox = QDoubleSpinBox()
        spinbox.setRange(0.01, 1.0)
        spinbox.setSingleStep(0.05)
        spinbox.setDecimals(2)
        spinbox.setValue(default)
        return spinbox

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        title = QLabel("Entrada de dados do estudo")
        title.setObjectName("panelTitle")
        subtitle = QLabel(
            "Organize o estudo por contexto operacional e mantenha os parametros "
            "compativeis com os formatos de intercambio do backend."
        )
        subtitle.setWordWrap(True)
        subtitle.setObjectName("panelSubtitle")

        tabs = QTabWidget()
        tabs.addTab(self._build_general_tab(), "Geral")
        tabs.addTab(self._build_sites_tab(), "Sites")
        tabs.addTab(self._build_model_tab(), "Modelo e Terreno")

        action_row = QHBoxLayout()
        self.validate_button = QPushButton("Validar entradas")
        self.validate_button.clicked.connect(self._validate_with_feedback)
        self.simulate_button = QPushButton("Executar estudo")
        self.simulate_button.clicked.connect(self.request_simulation)
        action_row.addWidget(self.validate_button)
        action_row.addStretch(1)
        action_row.addWidget(self.simulate_button)

        root_layout.addWidget(title)
        root_layout.addWidget(subtitle)
        root_layout.addWidget(tabs)
        root_layout.addLayout(action_row)

    def _build_general_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        study_group = QGroupBox("Resumo do estudo")
        study_form = QFormLayout(study_group)
        study_form.addRow("Nome", self.study_name_edit)
        study_form.addRow("Modo", self.mode_combo)
        study_form.addRow("Formato alvo", self.output_combo)
        study_form.addRow("Saida base", self.output_basename_edit)

        runtime_group = QGroupBox("Saidas e runtime")
        runtime_form = QFormLayout(runtime_group)
        runtime_form.addRow("Geracao visual", self.generate_kml_checkbox)
        runtime_form.addRow("Google Earth compactado", self.generate_kmz_checkbox)
        runtime_form.addRow("Execucao", self.single_thread_checkbox)

        layout.addWidget(study_group)
        layout.addWidget(runtime_group)
        layout.addStretch(1)
        return page

    def _build_sites_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        tx_group = QGroupBox("Transmissor")
        tx_form = QFormLayout(tx_group)
        tx_form.addRow("Nome", self.tx_name_edit)
        tx_form.addRow("Latitude", self.tx_lat_spin)
        tx_form.addRow("Longitude", self.tx_lon_spin)
        tx_form.addRow("Altura antena (m)", self.tx_height_spin)
        tx_pick_button = QPushButton("Capturar TX no mapa")
        tx_pick_button.clicked.connect(lambda: self._request_coordinate_pick("tx"))
        tx_form.addRow("", tx_pick_button)

        rx_form = QFormLayout(self.receiver_group)
        rx_form.addRow("Nome", self.rx_name_edit)
        rx_form.addRow("Latitude", self.rx_lat_spin)
        rx_form.addRow("Longitude", self.rx_lon_spin)
        rx_form.addRow("Altura antena (m)", self.rx_height_spin)
        rx_pick_button = QPushButton("Capturar RX no mapa")
        rx_pick_button.clicked.connect(lambda: self._request_coordinate_pick("rx"))
        rx_form.addRow("", rx_pick_button)

        coverage_form = QFormLayout(self.coverage_group)
        coverage_form.addRow("Altura RX de referencia (m)", self.coverage_rx_height_spin)
        coverage_form.addRow("Raio da analise (km)", self.coverage_radius_spin)
        coverage_form.addRow("Raster de cobertura", self.coverage_value_combo)

        layout.addWidget(tx_group)
        layout.addWidget(self.receiver_group)
        layout.addWidget(self.coverage_group)
        layout.addStretch(1)
        return page

    def _build_model_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        propagation_group = QGroupBox("Modelo de propagacao")
        propagation_form = QFormLayout(propagation_group)
        propagation_form.addRow("Motor", self.model_combo)
        propagation_form.addRow("Polarizacao", self.polarization_combo)
        propagation_form.addRow("Frequencia (MHz)", self.frequency_spin)
        propagation_form.addRow("ERP (W)", self.erp_spin)
        propagation_form.addRow("Constante dieletrica", self.earth_dielectric_spin)
        propagation_form.addRow("Condutividade do solo", self.ground_conductivity_spin)
        propagation_form.addRow("Bending atmosferico", self.atmospheric_bending_spin)
        propagation_form.addRow("Radio climate", self.radio_climate_combo)
        propagation_form.addRow("Fraction of situations", self.fraction_of_situations_spin)
        propagation_form.addRow("Fraction of time", self.fraction_of_time_spin)
        propagation_form.addRow("Referencia de altitude", self.msl_checkbox)

        terrain_group = QGroupBox("Terreno e dados")
        terrain_form = QFormLayout(terrain_group)
        terrain_row = QHBoxLayout()
        terrain_browse = QPushButton("Selecionar pasta DEM")
        terrain_browse.clicked.connect(self._choose_terrain_directory)
        terrain_row.addWidget(self.terrain_dir_edit)
        terrain_row.addWidget(terrain_browse)
        terrain_form.addRow("Fonte DEM/SDF", terrain_row)

        layout.addWidget(propagation_group)
        layout.addWidget(terrain_group)
        layout.addStretch(1)
        return page

    def reset_form(self) -> None:
        self.study_name_edit.setText("Estudo Inicial")
        self.output_basename_edit.setText("coverage_preview")
        self.terrain_dir_edit.clear()

        self.tx_name_edit.setText("TX Site")
        self.tx_lat_spin.setValue(-23.55052)
        self.tx_lon_spin.setValue(-46.633308)
        self.tx_height_spin.setValue(30.0)

        self.rx_name_edit.setText("RX Site")
        self.rx_lat_spin.setValue(-23.561414)
        self.rx_lon_spin.setValue(-46.65655)
        self.rx_height_spin.setValue(10.0)

        self.mode_combo.setCurrentIndex(0)
        self.model_combo.setCurrentIndex(0)
        self.output_combo.setCurrentIndex(0)
        self.coverage_value_combo.setCurrentIndex(0)
        self.polarization_combo.setCurrentIndex(0)
        self.radio_climate_combo.setCurrentIndex(4)

        self.frequency_spin.setValue(460.0)
        self.erp_spin.setValue(25.0)
        self.coverage_rx_height_spin.setValue(10.0)
        self.coverage_radius_spin.setValue(30.0)
        self.earth_dielectric_spin.setValue(15.0)
        self.ground_conductivity_spin.setValue(0.005)
        self.atmospheric_bending_spin.setValue(301.0)
        self.fraction_of_situations_spin.setValue(0.5)
        self.fraction_of_time_spin.setValue(0.5)

        self.generate_kml_checkbox.setChecked(True)
        self.generate_kmz_checkbox.setChecked(False)
        self.single_thread_checkbox.setChecked(False)
        self.msl_checkbox.setChecked(False)

        self._update_mode_state()
        self.focus_primary_field()
        self.study_name_changed.emit(self.current_study_name())
        self._emit_map_context()

    def focus_primary_field(self) -> None:
        self.study_name_edit.setFocus()
        self.study_name_edit.selectAll()

    def current_study_name(self) -> str:
        name = self.study_name_edit.text().strip()
        return name or "Sem nome"

    def build_map_context(self) -> dict[str, object]:
        mode = self.mode_combo.currentData()
        receiver_context: dict[str, object] | None = None
        if mode is StudyMode.POINT_TO_POINT:
            receiver_context = {
                "name": self.rx_name_edit.text().strip() or "RX",
                "latitude": self.rx_lat_spin.value(),
                "longitude": self.rx_lon_spin.value(),
            }

        return {
            "study_name": self.current_study_name(),
            "mode": mode.value,
            "transmitter": {
                "name": self.tx_name_edit.text().strip() or "TX",
                "latitude": self.tx_lat_spin.value(),
                "longitude": self.tx_lon_spin.value(),
            },
            "receiver": receiver_context,
        }

    def validate_study(self) -> StudyDefinition:
        return self.build_study_definition()

    def apply_map_coordinates(self, role: str, latitude: float, longitude: float) -> None:
        if role == "tx":
            self.tx_lat_spin.setValue(latitude)
            self.tx_lon_spin.setValue(longitude)
            return
        if role == "rx":
            self.rx_lat_spin.setValue(latitude)
            self.rx_lon_spin.setValue(longitude)

    def _request_coordinate_pick(self, role: str) -> None:
        self.map_coordinate_pick_requested.emit(role)

    def request_simulation(self) -> None:
        try:
            study = self.build_study_definition()
        except Exception as exc:
            QMessageBox.critical(self, "Configuracao invalida", str(exc))
            return
        self.simulate_requested.emit(study)

    def _validate_with_feedback(self) -> None:
        try:
            study = self.validate_study()
        except Exception as exc:
            QMessageBox.critical(self, "Validacao falhou", str(exc))
            return
        QMessageBox.information(
            self,
            "Entradas validadas",
            f"O estudo '{study.name}' esta consistente para execucao.",
        )

    def _choose_terrain_directory(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "Selecionar diretorio DEM",
            self.terrain_dir_edit.text(),
        )
        if selected:
            self.terrain_dir_edit.setText(selected)

    def _update_mode_state(self) -> None:
        is_point_to_point = self.mode_combo.currentData() is StudyMode.POINT_TO_POINT
        self.receiver_group.setEnabled(is_point_to_point)
        self.coverage_group.setEnabled(not is_point_to_point)
        self._emit_map_context()

    def _emit_map_context(self, *args: object) -> None:
        del args
        self.map_context_changed.emit(self.build_map_context())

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
            earth_dielectric_constant=self.earth_dielectric_spin.value(),
            ground_conductivity=self.ground_conductivity_spin.value(),
            atmospheric_bending=self.atmospheric_bending_spin.value(),
            radio_climate=int(self.radio_climate_combo.currentData()),
            fraction_of_situations=self.fraction_of_situations_spin.value(),
            fraction_of_time=self.fraction_of_time_spin.value(),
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
            coverage_value_mode=self.coverage_value_combo.currentData(),
            output_basename=self.output_basename_edit.text(),
            output_format=self.output_combo.currentData(),
            generate_kml=self.generate_kml_checkbox.isChecked(),
            generate_kmz=self.generate_kmz_checkbox.isChecked(),
            use_single_thread=self.single_thread_checkbox.isChecked(),
            altitude_reference=(
                AltitudeReference.MSL
                if self.msl_checkbox.isChecked()
                else AltitudeReference.AGL
            ),
            terrain_directory=Path(terrain_directory) if terrain_directory else None,
        )
