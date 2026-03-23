from __future__ import annotations

import math

from prosys.domain.execution import EngineCapabilities, SimulationSummary
from prosys.domain.study import StudyDefinition, StudyMode


class NativePropagationEngine:
    name = "Prosys Native Engine"
    version = "0.1.0"

    def describe_capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            engine_name=self.name,
            engine_version=self.version,
            supports_free_space=True,
            supports_line_of_sight=True,
            supports_terrain=False,
            supports_clutter=False,
            supports_batch=False,
            diagnostics="Motor inicial proprio com FSPL e horizonte radioeletrico.",
        )

    def preview_plan(self, study: StudyDefinition) -> str:
        lines = [
            f"Motor: {self.name} {self.version}",
            f"Estudo: {study.name}",
            f"Modo: {study.mode.value}",
            f"Transmissor: {study.transmitter.name}",
            f"Frequencia: {study.propagation.frequency_mhz:.3f} MHz",
            f"ERP: {study.propagation.erp_watts:.3f} W",
            f"Modelo atual: espaco livre + horizonte radioeletrico",
        ]
        if study.mode is StudyMode.POINT_TO_POINT and study.receiver is not None:
            lines.append(f"Receptor: {study.receiver.name}")
        else:
            lines.append(f"Raio de cobertura: {study.coverage_radius_km:.3f} km")
            lines.append(f"Altura RX de referencia: {study.coverage_rx_height_m:.3f} m")
        if study.terrain_directory is not None:
            lines.append(f"Fonte DEM/terreno futura: {study.terrain_directory}")
        return "\n".join(lines)

    def simulate(self, study: StudyDefinition) -> SimulationSummary:
        if study.mode is StudyMode.POINT_TO_POINT:
            return self._simulate_point_to_point(study)
        return self._simulate_coverage(study)

    def _simulate_point_to_point(self, study: StudyDefinition) -> SimulationSummary:
        receiver = study.receiver
        if receiver is None:
            raise ValueError("Point-to-point simulation requires a receiver.")

        distance_km = haversine_km(
            study.transmitter.latitude_deg,
            study.transmitter.longitude_deg,
            receiver.latitude_deg,
            receiver.longitude_deg,
        )
        horizon_km = radio_horizon_km(study.transmitter.antenna_height_m, receiver.antenna_height_m)
        path_loss_db = free_space_path_loss_db(study.propagation.frequency_mhz, distance_km)
        rx_power_dbm = received_power_dbm(study.propagation.erp_watts, path_loss_db)

        return SimulationSummary(
            study_name=study.name,
            mode=study.mode.value,
            engine_name=self.name,
            distance_km=distance_km,
            horizon_km=horizon_km,
            path_loss_db=path_loss_db,
            received_power_dbm=rx_power_dbm,
            line_of_sight_available=distance_km <= horizon_km,
            notes="Calculo inicial proprio baseado em FSPL e horizonte radioeletrico.",
            details={
                "transmitter_height_m": study.transmitter.antenna_height_m,
                "receiver_height_m": receiver.antenna_height_m,
                "frequency_mhz": study.propagation.frequency_mhz,
                "erp_watts": study.propagation.erp_watts,
            },
        )

    def _simulate_coverage(self, study: StudyDefinition) -> SimulationSummary:
        distance_km = study.coverage_radius_km
        horizon_km = radio_horizon_km(study.transmitter.antenna_height_m, study.coverage_rx_height_m)
        path_loss_db = free_space_path_loss_db(study.propagation.frequency_mhz, distance_km)
        rx_power_dbm = received_power_dbm(study.propagation.erp_watts, path_loss_db)

        return SimulationSummary(
            study_name=study.name,
            mode=study.mode.value,
            engine_name=self.name,
            distance_km=distance_km,
            horizon_km=horizon_km,
            path_loss_db=path_loss_db,
            received_power_dbm=rx_power_dbm,
            line_of_sight_available=distance_km <= horizon_km,
            notes="Resumo da borda de cobertura usando o mesmo motor nativo inicial.",
            details={
                "coverage_radius_km": study.coverage_radius_km,
                "coverage_receiver_height_m": study.coverage_rx_height_m,
                "frequency_mhz": study.propagation.frequency_mhz,
                "erp_watts": study.propagation.erp_watts,
            },
        )


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6_371.0088
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    return 2.0 * earth_radius_km * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def free_space_path_loss_db(frequency_mhz: float, distance_km: float) -> float:
    effective_distance = max(distance_km, 0.001)
    return 32.44 + 20.0 * math.log10(frequency_mhz) + 20.0 * math.log10(effective_distance)


def radio_horizon_km(tx_height_m: float, rx_height_m: float) -> float:
    return 3.57 * (math.sqrt(max(tx_height_m, 0.0)) + math.sqrt(max(rx_height_m, 0.0)))


def received_power_dbm(erp_watts: float, path_loss_db: float) -> float | None:
    if erp_watts <= 0.0:
        return None
    erp_dbm = 10.0 * math.log10(erp_watts * 1_000.0)
    return erp_dbm - path_loss_db
