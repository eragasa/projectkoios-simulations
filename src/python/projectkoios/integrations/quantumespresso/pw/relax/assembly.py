"""Assemble fixed-cell Quantum ESPRESSO ``pw.x`` relaxation input."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.integrations.quantumespresso.pw.calculation import (
    QePwCalculationEnum,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.assembly import (
    QePwInputAssembler,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.model import QePwInputFile
from projectkoios.integrations.quantumespresso.pw.relax.configuration import (
    QePwRelaxConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.relaxation.assembly import (
    assemble_relaxation_input_file,
)
from projectkoios.simulations.dft.pw.relaxation.base import PwDftRelaxationScope
from projectkoios.simulations.dft.pw.relaxation.specification import (
    PwDftRelaxationSpecification,
)
from projectkoios.simulations.structure import StructureResolution


@dataclass(frozen=True, slots=True)
class QePwRelaxInputAssembler(QePwInputAssembler):
    """Assemble fixed-cell ionic relaxation input with no ``&CELL`` namelist."""

    specification: PwDftRelaxationSpecification
    structure: StructureResolution
    configuration: QePwRelaxConfiguration

    def __post_init__(self) -> None:
        if type(self.specification) is not PwDftRelaxationSpecification:
            raise TypeError("specification must be a PwDftRelaxationSpecification")
        if type(self.structure) is not StructureResolution:
            raise TypeError("structure must be a StructureResolution")
        if type(self.configuration) is not QePwRelaxConfiguration:
            raise TypeError("configuration must be a QePwRelaxConfiguration")

    def assemble(self) -> QePwInputFile:
        """Return exact native QE ``relax`` input."""
        if self.specification.scope is not PwDftRelaxationScope.ATOMIC_POSITIONS:
            raise ValueError("relax requires atomic-positions-only scope")
        return assemble_relaxation_input_file(
            self.specification,
            self.structure,
            self.configuration,
            calculation=QePwCalculationEnum.RELAX,
            lattice_vector_options=None,
        )


__all__ = ("QePwRelaxInputAssembler",)
