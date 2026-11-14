"""Quantum ESPRESSO implementation of the common SCF integration contract."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from projectkoios.integrations.quantumespresso.pw.configuration import (
    QePwConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.scf import (
    data_extraction as qe_data_extraction,
)
from projectkoios.integrations.quantumespresso.pw.scf import (
    preparation as qe_preparation,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import CalculatorInputRecord
from projectkoios.simulations.dft.pw.scf.base import PwDftScfObservation
from projectkoios.simulations.dft.pw.scf.integration import PwDftScfIntegration
from projectkoios.simulations.dft.pw.scf.request import PwDftScfRequest
from projectkoios.simulations.structure import StructureResolution


@dataclass(frozen=True, slots=True)
class QePwDftScfIntegration(PwDftScfIntegration):
    """Compose maintained QE input preparation and retained-data extraction."""

    artifact_root: Path
    configuration: QePwConfiguration

    def __post_init__(self) -> None:
        if not self.artifact_root.is_dir() or self.artifact_root.is_symlink():
            raise ValueError("artifact_root must be an existing nonsymlink directory")
        if type(self.configuration) is not QePwConfiguration:
            raise TypeError("configuration must be a QePwConfiguration")

    @property
    def integration_id(self) -> CalculatorIntegrationEnum:
        """Select the Quantum ESPRESSO calculator integration."""
        return CalculatorIntegrationEnum.QUANTUM_ESPRESSO

    def prepare(
        self,
        request: PwDftScfRequest,
        structure: StructureResolution,
    ) -> CalculatorInputRecord:
        """Prepare common intent through the maintained QE input assembler."""
        # Resolution stays explicit at the integration boundary: a provider may
        # consume verified geometry, but it may not silently locate structure bytes.
        return qe_preparation.QeScfInputPreparer(
            configuration=self.configuration
        ).prepare(request, structure)

    def analyze(self, output_artifact_id: str) -> PwDftScfObservation:
        """Normalize one retained successful ``pw.x`` observation."""
        return (
            qe_data_extraction.QeScfDataExtractor(artifact_root=self.artifact_root)
            .extract(output_artifact_id)
            .observation
        )
