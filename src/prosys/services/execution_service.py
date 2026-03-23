from __future__ import annotations

from pathlib import Path

from prosys.domain.execution import EngineCapabilities, SimulationSummary
from prosys.domain.study import StudyDefinition
from prosys.engine.native_engine import NativePropagationEngine


class ExecutionService:
    def __init__(self, engine: NativePropagationEngine) -> None:
        self.engine = engine

    def engine_capabilities(self) -> EngineCapabilities:
        return self.engine.describe_capabilities()

    def preview_plan(self, study: StudyDefinition) -> str:
        return self.engine.preview_plan(study)

    def simulate(
        self,
        study: StudyDefinition,
        output_dir: Path | None = None,
    ) -> SimulationSummary:
        return self.engine.simulate(study, output_dir=output_dir)
