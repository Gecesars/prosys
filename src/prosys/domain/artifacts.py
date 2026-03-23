from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class ArtifactKind(StrEnum):
    MAP = "map"
    REPORT = "report"
    KML = "kml"
    KMZ = "kmz"
    GEOTIFF = "geotiff"
    DATA = "data"
    LOG = "log"


@dataclass(slots=True)
class ExecutionArtifact:
    kind: ArtifactKind
    path: Path
    description: str
