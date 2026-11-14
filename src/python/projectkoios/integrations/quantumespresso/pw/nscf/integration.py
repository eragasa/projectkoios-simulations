"""Compose maintained QE NSCF input preparation and native-data extraction."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.integrations.quantumespresso.pw.nscf.configuration import (
    QePwNscfConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.nscf.data_extraction import (
    QeNscfData,
    QeNscfDataExtractor,
)
from projectkoios.integrations.quantumespresso.pw.nscf.preparation import (
    QeNscfPreparedInput,
    QePwNscfInputPreparer,
)
from projectkoios.integrations.quantumespresso.qexsd.records import QexsdDocument
from projectkoios.simulations.execution import CalculatorExecutionRecord
from projectkoios.simulations.structure import StructureResolution


@dataclass(frozen=True, slots=True)
class QeNscfIntegration:
    """Prepare and extract one NSCF calculation without workflow ownership."""

    configuration: QePwNscfConfiguration

    def __post_init__(self) -> None:
        if type(self.configuration) is not QePwNscfConfiguration:
            raise TypeError("configuration must be a QePwNscfConfiguration")

    def prepare(self, structure: StructureResolution) -> QeNscfPreparedInput:
        """Prepare an exact resolved structure as typed QE input."""
        return QePwNscfInputPreparer(self.configuration).prepare(structure)

    def extract(
        self,
        *,
        stdout_payload: bytes,
        stderr_payload: bytes,
        qexsd_document: QexsdDocument,
        execution: CalculatorExecutionRecord | None = None,
    ) -> QeNscfData:
        """Extract native NSCF evidence against the configured dimensions."""
        return QeNscfDataExtractor(
            expected_band_count=self.configuration.band_count,
            expected_kpoint_count=len(self.configuration.kpoints),
            stdout_relative_path="pw.out",
            stderr_relative_path="pw.err",
        ).extract(
            stdout_payload=stdout_payload,
            stderr_payload=stderr_payload,
            qexsd_document=qexsd_document,
            execution=execution,
        )
