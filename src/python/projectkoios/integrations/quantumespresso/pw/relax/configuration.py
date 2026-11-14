"""QE-native configuration for fixed-cell ``pw.x`` relaxation input."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.integrations.quantumespresso.pw.configuration import (
    QePwConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.ions import (
    QeIonDynamics,
)


@dataclass(frozen=True, slots=True)
class QePwRelaxConfiguration(QePwConfiguration):
    """Declare native choices for fixed-cell ``pw.x`` relaxation."""

    ion_dynamics: QeIonDynamics

    def __post_init__(self) -> None:
        super(QePwRelaxConfiguration, self).__post_init__()
        if type(self.ion_dynamics) is not QeIonDynamics:
            raise TypeError("ion_dynamics must be a QeIonDynamics")


__all__ = ("QePwRelaxConfiguration",)
