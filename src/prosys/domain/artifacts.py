from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class ArtifactKind(str, Enum):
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

