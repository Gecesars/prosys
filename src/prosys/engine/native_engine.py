from __future__ import annotations

import base64
import math
import re
from pathlib import Path

from prosys.domain.execution import EngineCapabilities, SimulationSummary
from prosys.domain.study import CoverageValueMode, StudyDefinition, StudyMode


def _slugify(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return normalized or "study"


class NativePropagationEngine:
    name = "Prosys Native Engine"
    version = "0.2.0"

    def describe_capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            engine_name=self.name,
            engine_version=self.version,
            supports_free_space=True,
            supports_line_of_sight=True,
            supports_terrain=False,
            supports_clutter=False,
            supports_batch=False,
            diagnostics=(
                "Motor nativo com FSPL, horizonte radioeletrico, raster de cobertura "
                "em grade regular e perfil geometrico entre pontos."
            ),
        )

    def preview_plan(self, study: StudyDefinition) -> str:
        lines = [
            f"Motor: {self.name} {self.version}",
            f"Estudo: {study.name}",
            f"Modo: {study.mode.value}",
            f"Transmissor: {study.transmitter.name}",
            f"Frequencia: {study.propagation.frequency_mhz:.3f} MHz",
            f"ERP: {study.propagation.erp_watts:.3f} W",
            "Modelo atual: espaco livre + horizonte radioeletrico + produtos graficos",
        ]
        if study.mode is StudyMode.POINT_TO_POINT and study.receiver is not None:
            lines.append(f"Receptor: {study.receiver.name}")
            lines.append("Produto grafico: perfil geometrico do enlace")
        else:
            lines.append(f"Raio de cobertura: {study.coverage_radius_km:.3f} km")
            lines.append(f"Altura RX de referencia: {study.coverage_rx_height_m:.3f} m")
            lines.append(f"Raster de cobertura: {study.coverage_value_mode.value}")
        if study.terrain_directory is not None:
            lines.append(f"Fonte DEM/terreno futura: {study.terrain_directory}")
        return "\n".join(lines)

    def simulate(
        self,
        study: StudyDefinition,
        output_dir: Path | None = None,
    ) -> SimulationSummary:
        resolved_output_dir = Path(output_dir) if output_dir is not None else None
        if resolved_output_dir is not None:
            resolved_output_dir.mkdir(parents=True, exist_ok=True)

        if study.mode is StudyMode.POINT_TO_POINT:
            return self._simulate_point_to_point(study, resolved_output_dir)
        return self._simulate_coverage(study, resolved_output_dir)

    def _simulate_point_to_point(
        self,
        study: StudyDefinition,
        output_dir: Path | None,
    ) -> SimulationSummary:
        receiver = study.receiver
        if receiver is None:
            raise ValueError("Point-to-point simulation requires a receiver.")

        distance_km = haversine_km(
            study.transmitter.latitude_deg,
            study.transmitter.longitude_deg,
            receiver.latitude_deg,
            receiver.longitude_deg,
        )
        horizon_km = radio_horizon_km(
            study.transmitter.antenna_height_m,
            receiver.antenna_height_m,
        )
        path_loss_db = free_space_path_loss_db(study.propagation.frequency_mhz, distance_km)
        rx_power_dbm = received_power_dbm(study.propagation.erp_watts, path_loss_db)

        details: dict[str, object] = {
            "transmitter_height_m": study.transmitter.antenna_height_m,
            "receiver_height_m": receiver.antenna_height_m,
            "frequency_mhz": study.propagation.frequency_mhz,
            "erp_watts": study.propagation.erp_watts,
        }
        notes = "Calculo proprio baseado em FSPL e horizonte radioeletrico."

        if output_dir is not None:
            profile_details = self._build_point_to_point_profile(
                study,
                distance_km,
                output_dir,
            )
            details.update(profile_details)
            notes += " Perfil geometrico do enlace foi gerado para visualizacao."

        return SimulationSummary(
            study_name=study.name,
            mode=study.mode.value,
            engine_name=self.name,
            distance_km=distance_km,
            horizon_km=horizon_km,
            path_loss_db=path_loss_db,
            received_power_dbm=rx_power_dbm,
            line_of_sight_available=distance_km <= horizon_km,
            notes=notes,
            details=details,
        )

    def _simulate_coverage(
        self,
        study: StudyDefinition,
        output_dir: Path | None,
    ) -> SimulationSummary:
        distance_km = study.coverage_radius_km
        horizon_km = radio_horizon_km(
            study.transmitter.antenna_height_m,
            study.coverage_rx_height_m,
        )
        path_loss_db = free_space_path_loss_db(study.propagation.frequency_mhz, distance_km)
        rx_power_dbm = received_power_dbm(study.propagation.erp_watts, path_loss_db)

        details: dict[str, object] = {
            "coverage_radius_km": study.coverage_radius_km,
            "coverage_receiver_height_m": study.coverage_rx_height_m,
            "coverage_value_mode": study.coverage_value_mode.value,
            "frequency_mhz": study.propagation.frequency_mhz,
            "erp_watts": study.propagation.erp_watts,
        }
        notes = "Resumo da borda de cobertura usando o motor nativo inicial."

        if output_dir is not None:
            raster_details = self._build_coverage_raster(study, output_dir)
            details.update(raster_details)
            notes += " Mancha raster foi gerada em grade regular."

        return SimulationSummary(
            study_name=study.name,
            mode=study.mode.value,
            engine_name=self.name,
            distance_km=distance_km,
            horizon_km=horizon_km,
            path_loss_db=path_loss_db,
            received_power_dbm=rx_power_dbm,
            line_of_sight_available=distance_km <= horizon_km,
            notes=notes,
            details=details,
        )

    def _build_point_to_point_profile(
        self,
        study: StudyDefinition,
        distance_km: float,
        output_dir: Path,
    ) -> dict[str, object]:
        receiver = study.receiver
        if receiver is None:
            return {}

        pyplot = _load_pyplot()
        safe_name = _slugify(study.output_basename or study.name)
        profile_path = output_dir / f"{safe_name}-profile.png"

        sample_count = max(64, min(256, int(distance_km * 4) + 48))
        distances = [
            distance_km * index / max(sample_count - 1, 1)
            for index in range(sample_count)
        ]
        los_profile = [
            study.transmitter.antenna_height_m
            + (
                (receiver.antenna_height_m - study.transmitter.antenna_height_m)
                * (distance / max(distance_km, 0.001))
            )
            for distance in distances
        ]
        effective_curvature = [
            effective_earth_bulge_m(distance, distance_km)
            for distance in distances
        ]
        minimum_clearance = min(
            los_height - bulge
            for los_height, bulge in zip(los_profile, effective_curvature, strict=True)
        )

        figure, axis = pyplot.subplots(figsize=(8.4, 4.5), dpi=160)
        axis.fill_between(
            distances,
            [0.0] * sample_count,
            effective_curvature,
            color="#d7dee6",
            alpha=0.85,
            label="Curvatura efetiva",
        )
        axis.plot(
            distances,
            los_profile,
            color="#0f766e",
            linewidth=2.3,
            label="Linha de visada",
        )
        axis.scatter(
            [0.0, distance_km],
            [study.transmitter.antenna_height_m, receiver.antenna_height_m],
            color="#1d4ed8",
            s=48,
            zorder=5,
        )
        axis.set_title(f"Perfil do enlace: {study.transmitter.name} -> {receiver.name}")
        axis.set_xlabel("Distancia (km)")
        axis.set_ylabel("Altura relativa (m)")
        axis.grid(True, alpha=0.25)
        axis.legend(loc="upper right")
        axis.text(
            0.02,
            0.04,
            (
                f"Distancia: {distance_km:.2f} km\n"
                f"Clearance minimo estimado: {minimum_clearance:.2f} m"
            ),
            transform=axis.transAxes,
            fontsize=8.6,
            bbox={
                "facecolor": "white",
                "edgecolor": "#cbd5e1",
                "boxstyle": "round,pad=0.35",
            },
        )
        figure.tight_layout()
        figure.savefig(profile_path, bbox_inches="tight")
        pyplot.close(figure)

        return {
            "profile_plot_path": str(profile_path),
            "profile_start_latitude": study.transmitter.latitude_deg,
            "profile_start_longitude": study.transmitter.longitude_deg,
            "profile_end_latitude": receiver.latitude_deg,
            "profile_end_longitude": receiver.longitude_deg,
            "profile_sample_count": sample_count,
            "profile_clearance_m": minimum_clearance,
        }

    def _build_coverage_raster(
        self,
        study: StudyDefinition,
        output_dir: Path,
    ) -> dict[str, object]:
        pyplot = _load_pyplot()
        safe_name = _slugify(study.output_basename or study.name)
        overlay_path = output_dir / f"{safe_name}-coverage-overlay.png"
        preview_path = output_dir / f"{safe_name}-coverage-preview.png"

        radius_km = study.coverage_radius_km
        grid_size = coverage_grid_size(radius_km)
        values: list[list[float]] = []
        finite_values: list[float] = []

        for row_index in range(grid_size):
            north_km = -radius_km + (2.0 * radius_km * row_index / (grid_size - 1))
            row_values: list[float] = []
            for col_index in range(grid_size):
                east_km = -radius_km + (2.0 * radius_km * col_index / (grid_size - 1))
                distance = math.hypot(east_km, north_km)
                if distance > radius_km:
                    row_values.append(float("nan"))
                    continue

                if study.coverage_value_mode is CoverageValueMode.DBM:
                    value = received_power_dbm(
                        study.propagation.erp_watts,
                        free_space_path_loss_db(
                            study.propagation.frequency_mhz,
                            distance,
                        ),
                    )
                else:
                    value = field_strength_dbuv_m(study.propagation.erp_watts, distance)

                if value is None:
                    row_values.append(float("nan"))
                    continue

                row_values.append(value)
                finite_values.append(value)
            values.append(row_values)

        if not finite_values:
            return {}

        south_lat, _ = offset_lat_lon(
            study.transmitter.latitude_deg,
            study.transmitter.longitude_deg,
            0.0,
            -radius_km,
        )
        north_lat, _ = offset_lat_lon(
            study.transmitter.latitude_deg,
            study.transmitter.longitude_deg,
            0.0,
            radius_km,
        )
        _, west_lon = offset_lat_lon(
            study.transmitter.latitude_deg,
            study.transmitter.longitude_deg,
            -radius_km,
            0.0,
        )
        _, east_lon = offset_lat_lon(
            study.transmitter.latitude_deg,
            study.transmitter.longitude_deg,
            radius_km,
            0.0,
        )

        minimum_value = min(finite_values)
        maximum_value = max(finite_values)
        if math.isclose(minimum_value, maximum_value, rel_tol=1e-6, abs_tol=1e-6):
            minimum_value -= 1.0
            maximum_value += 1.0

        colormap_name = (
            "inferno"
            if study.coverage_value_mode is CoverageValueMode.DBM
            else "viridis"
        )
        colormap = pyplot.get_cmap(colormap_name).copy()
        colormap.set_bad(alpha=0.0)

        overlay_figure, overlay_axis = pyplot.subplots(figsize=(6.6, 6.6), dpi=170)
        overlay_figure.patch.set_alpha(0.0)
        overlay_axis.set_facecolor((0.0, 0.0, 0.0, 0.0))
        overlay_axis.imshow(
            values,
            origin="lower",
            extent=[west_lon, east_lon, south_lat, north_lat],
            cmap=colormap,
            vmin=minimum_value,
            vmax=maximum_value,
            interpolation="bilinear",
            alpha=0.78,
        )
        overlay_axis.axis("off")
        overlay_figure.subplots_adjust(0.0, 0.0, 1.0, 1.0)
        overlay_figure.savefig(overlay_path, transparent=True, pad_inches=0.0)
        pyplot.close(overlay_figure)

        preview_figure, preview_axis = pyplot.subplots(figsize=(7.2, 6.4), dpi=160)
        raster_image = preview_axis.imshow(
            values,
            origin="lower",
            extent=[west_lon, east_lon, south_lat, north_lat],
            cmap=colormap,
            vmin=minimum_value,
            vmax=maximum_value,
        )
        preview_axis.set_title(
            f"Mancha de cobertura ({coverage_metric_label(study.coverage_value_mode)})"
        )
        preview_axis.set_xlabel("Longitude")
        preview_axis.set_ylabel("Latitude")
        preview_axis.grid(False)
        color_bar = preview_figure.colorbar(raster_image, ax=preview_axis, shrink=0.88)
        color_bar.set_label(coverage_metric_label(study.coverage_value_mode))
        preview_figure.tight_layout()
        preview_figure.savefig(preview_path, bbox_inches="tight")
        pyplot.close(preview_figure)

        return {
            "coverage_overlay_path": str(overlay_path),
            "coverage_overlay_data_url": png_data_url(overlay_path),
            "coverage_preview_path": str(preview_path),
            "coverage_bounds_south": south_lat,
            "coverage_bounds_west": west_lon,
            "coverage_bounds_north": north_lat,
            "coverage_bounds_east": east_lon,
            "coverage_grid_size": grid_size,
            "coverage_minimum_value": minimum_value,
            "coverage_maximum_value": maximum_value,
            "coverage_metric_label": coverage_metric_label(study.coverage_value_mode),
        }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6_371.0088
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    return 2.0 * earth_radius_km * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def offset_lat_lon(
    latitude_deg: float,
    longitude_deg: float,
    east_offset_km: float,
    north_offset_km: float,
) -> tuple[float, float]:
    lat_offset_deg = north_offset_km / 110.574
    lon_scale = 111.320 * math.cos(math.radians(latitude_deg))
    lon_offset_deg = 0.0 if abs(lon_scale) < 1e-9 else east_offset_km / lon_scale
    return latitude_deg + lat_offset_deg, longitude_deg + lon_offset_deg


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


def field_strength_dbuv_m(erp_watts: float, distance_km: float) -> float | None:
    if erp_watts <= 0.0:
        return None
    effective_distance = max(distance_km, 0.001)
    return 76.92 + 10.0 * math.log10(erp_watts) - 20.0 * math.log10(effective_distance)


def effective_earth_bulge_m(distance_from_tx_km: float, total_path_km: float) -> float:
    effective_earth_factor = 4.0 / 3.0
    return (distance_from_tx_km * (total_path_km - distance_from_tx_km)) / (
        12.75 * effective_earth_factor
    )


def coverage_grid_size(radius_km: float) -> int:
    size = int(max(81, min(221, round(radius_km * 6.0))))
    return size if size % 2 == 1 else size + 1


def coverage_metric_label(mode: CoverageValueMode) -> str:
    return "dBm" if mode is CoverageValueMode.DBM else "dBuV/m"


def png_data_url(path: Path) -> str:
    encoded = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _load_pyplot():
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot

    return pyplot
