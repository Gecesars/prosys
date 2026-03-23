from pathlib import Path

from prosys.domain.propagation import PropagationParameters
from prosys.domain.site import Site
from prosys.domain.study import CoverageValueMode, StudyDefinition, StudyMode
from prosys.engine.native_engine import NativePropagationEngine


def test_native_engine_simulates_point_to_point_link() -> None:
    engine = NativePropagationEngine()
    study = StudyDefinition(
        name="Enlace teste",
        mode=StudyMode.POINT_TO_POINT,
        transmitter=Site("TX", -23.55052, -46.633308, 40.0),
        receiver=Site("RX", -23.561414, -46.65655, 12.0),
        propagation=PropagationParameters(frequency_mhz=460.0, erp_watts=25.0),
    )

    summary = engine.simulate(study)

    assert summary.distance_km is not None
    assert summary.distance_km > 0.0
    assert summary.path_loss_db is not None
    assert summary.path_loss_db > 0.0
    assert summary.engine_name == "Prosys Native Engine"


def test_native_engine_simulates_coverage_edge() -> None:
    engine = NativePropagationEngine()
    study = StudyDefinition(
        name="Cobertura teste",
        mode=StudyMode.COVERAGE,
        transmitter=Site("TX", -23.55052, -46.633308, 40.0),
        propagation=PropagationParameters(frequency_mhz=460.0, erp_watts=25.0),
        coverage_radius_km=18.0,
        coverage_rx_height_m=8.0,
    )

    summary = engine.simulate(study)

    assert summary.distance_km == 18.0
    assert summary.received_power_dbm is not None
    assert summary.path_loss_db is not None


def test_native_engine_generates_profile_plot_for_point_to_point(
    tmp_path: Path,
) -> None:
    engine = NativePropagationEngine()
    study = StudyDefinition(
        name="Perfil teste",
        mode=StudyMode.POINT_TO_POINT,
        transmitter=Site("TX", -23.55052, -46.633308, 42.0),
        receiver=Site("RX", -23.561414, -46.65655, 12.0),
        propagation=PropagationParameters(frequency_mhz=460.0, erp_watts=25.0),
    )

    summary = engine.simulate(study, output_dir=tmp_path)

    profile_plot_path = Path(str(summary.details["profile_plot_path"]))
    assert profile_plot_path.exists()
    assert profile_plot_path.suffix == ".png"
    assert float(summary.details["profile_clearance_m"]) != 0.0
    assert int(summary.details["profile_sample_count"]) >= 64


def test_native_engine_generates_coverage_raster_in_dbuv_m(
    tmp_path: Path,
) -> None:
    engine = NativePropagationEngine()
    study = StudyDefinition(
        name="Cobertura dbuvm",
        mode=StudyMode.COVERAGE,
        transmitter=Site("TX", -23.55052, -46.633308, 40.0),
        propagation=PropagationParameters(frequency_mhz=107.9, erp_watts=3000.0),
        coverage_radius_km=24.0,
        coverage_rx_height_m=8.0,
        coverage_value_mode=CoverageValueMode.DBUV_M,
    )

    summary = engine.simulate(study, output_dir=tmp_path)

    overlay_path = Path(str(summary.details["coverage_overlay_path"]))
    preview_path = Path(str(summary.details["coverage_preview_path"]))
    assert overlay_path.exists()
    assert preview_path.exists()
    assert str(summary.details["coverage_overlay_data_url"]).startswith(
        "data:image/png;base64,"
    )
    assert summary.details["coverage_metric_label"] == "dBuV/m"
    assert float(summary.details["coverage_maximum_value"]) > float(
        summary.details["coverage_minimum_value"]
    )
    assert int(summary.details["coverage_grid_size"]) % 2 == 1
