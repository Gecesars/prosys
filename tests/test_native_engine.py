from prosys.domain.propagation import PropagationParameters
from prosys.domain.site import Site
from prosys.domain.study import StudyDefinition, StudyMode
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
