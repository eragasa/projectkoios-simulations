"""Quantum ESPRESSO plane-wave pseudopotential bindings."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Self

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pseudopotential import DftPwPseudopotential


@dataclass(frozen=True, slots=True)
class QePwPseudopotential(DftPwPseudopotential):
    """Bind an exact QE ``pw.x`` pseudopotential to optional local deployment."""

    path: Path | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        DftPwPseudopotential.__post_init__(self)
        if self.calculator is not CalculatorIntegrationEnum.QUANTUM_ESPRESSO:
            raise ValueError("QE PW pseudopotentials must target Quantum ESPRESSO")
        if self.path is not None:
            self.verify_path(self.path)

    def at_path(self, path: Path) -> Self:
        """Return the same exact pseudopotential at one verified local path."""
        if self.path is not None:
            raise ValueError("QE PW pseudopotential already has a deployment path")
        return replace(self, path=path)


__all__ = ("QePwPseudopotential",)
