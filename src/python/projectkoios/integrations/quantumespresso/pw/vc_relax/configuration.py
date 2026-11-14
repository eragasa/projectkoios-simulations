"""QE-native configuration for variable-cell ``pw.x`` relaxation input."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.integrations.quantumespresso.pw.inputfile.cell import (
    QeCellDegreesOfFreedom,
    QeCellDynamics,
)
from projectkoios.integrations.quantumespresso.pw.relax.configuration import (
    QePwRelaxConfiguration,
)


@dataclass(frozen=True, slots=True)
class QePwVcRelaxConfiguration(QePwRelaxConfiguration):
    """Declare native choices for variable-cell ``pw.x`` relaxation."""

    cell_dynamics: QeCellDynamics
    cell_degrees_of_freedom: QeCellDegreesOfFreedom

    def __post_init__(self) -> None:
        super(QePwVcRelaxConfiguration, self).__post_init__()
        if type(self.cell_dynamics) is not QeCellDynamics:
            raise TypeError("cell_dynamics must be a QeCellDynamics")
        if type(self.cell_degrees_of_freedom) is not QeCellDegreesOfFreedom:
            raise TypeError("cell_degrees_of_freedom must be a QeCellDegreesOfFreedom")


__all__ = ("QePwVcRelaxConfiguration",)
