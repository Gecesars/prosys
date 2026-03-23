from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from prosys.domain.artifacts import ExecutionArtifact


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(slots=True)
class EngineCapabilities:
    engine_name: str
    engine_version: str
    available: bool = True
    supports_free_space: bool = True
    supports_line_of_sight: bool = True
    supports_terrain: bool = False
    supports_clutter: bool = False
    supports_batch: bool = False
    diagnostics: str = ""


@dataclass(slots=True)
class SimulationSummary:
    study_name: str
    mode: str
    engine_name: str
    distance_km: float | None = None
    horizon_km: float | None = None
    path_loss_db: float | None = None
    received_power_dbm: float | None = None
    line_of_sight_available: bool | None = None
    notes: str = ""
    details: dict[str, str | float | bool] = field(default_factory=dict)


@dataclass(slots=True)
class ExecutionRecord:
    status: ExecutionStatus
    command: list[str] = field(default_factory=list)
    artifacts: list[ExecutionArtifact] = field(default_factory=list)
    logs: str = ""
    summary: SimulationSummary | None = None
