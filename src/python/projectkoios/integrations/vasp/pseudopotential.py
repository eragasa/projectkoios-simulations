"""VASP plane-wave pseudopotential bindings."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Self

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pseudopotential import DftPwPseudopotential


@dataclass(frozen=True, slots=True)
class VaspPwPseudopotential(DftPwPseudopotential):
    """Bind an exact VASP pseudopotential to optional local deployment."""

    path: Path | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        DftPwPseudopotential.__post_init__(self)
        if self.calculator is not CalculatorIntegrationEnum.VASP:
            raise ValueError("VASP PW pseudopotentials must target VASP")
        if self.path is not None:
            self.verify_path(self.path)

    def at_path(self, path: Path) -> Self:
        """Return the same exact pseudopotential at one verified local path."""
        if self.path is not None:
            raise ValueError("VASP PW pseudopotential already has a deployment path")
        return replace(self, path=path)


__all__ = ("VaspPwPseudopotential",)
