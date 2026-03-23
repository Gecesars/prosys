from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from prosys.domain.propagation import PropagationParameters
from prosys.domain.site import Site


class StudyMode(StrEnum):
    POINT_TO_POINT = "point_to_point"
    COVERAGE = "coverage"


class OutputFormat(StrEnum):
    PNG = "png"
    JPG = "jpg"
    GEOTIFF = "geotiff"


class CoverageValueMode(StrEnum):
    DBM = "dbm"
    DBUV_M = "dbuv_m"


class AltitudeReference(StrEnum):
    AGL = "agl"
    MSL = "msl"


@dataclass(slots=True)
class StudyDefinition:
    name: str
    transmitter: Site
    propagation: PropagationParameters
    mode: StudyMode = StudyMode.POINT_TO_POINT
    receiver: Site | None = None
    coverage_rx_height_m: float = 10.0
    coverage_radius_km: float = 30.0
    coverage_value_mode: CoverageValueMode = CoverageValueMode.DBM
    output_basename: str = "coverage"
    output_format: OutputFormat = OutputFormat.PNG
    generate_kml: bool = True
    generate_kmz: bool = False
    use_single_thread: bool = False
    altitude_reference: AltitudeReference = AltitudeReference.AGL
    terrain_directory: Path | None = None

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        self.output_basename = self.output_basename.strip() or "coverage"
        if not self.name:
            raise ValueError("Study name cannot be empty.")
        if self.mode is StudyMode.POINT_TO_POINT and self.receiver is None:
            raise ValueError("A receiver is required for point-to-point studies.")
        if self.coverage_rx_height_m < 0.0:
            raise ValueError("Coverage receiver height cannot be negative.")
        if self.coverage_radius_km <= 0.0:
            raise ValueError("Coverage radius must be greater than zero.")
        if self.terrain_directory is not None:
            self.terrain_directory = Path(self.terrain_directory)
