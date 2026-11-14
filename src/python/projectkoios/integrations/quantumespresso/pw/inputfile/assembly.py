"""Public assembly hierarchy for Quantum ESPRESSO ``pw.x`` input."""

from __future__ import annotations

from abc import ABC, abstractmethod

from projectkoios.integrations.quantumespresso.pw.inputfile.model import QePwInputFile


class QePwInputAssembler(ABC):
    """Assemble one validated calculation-specific ``pw.x`` input record."""

    __slots__ = ()

    @abstractmethod
    def assemble(self) -> QePwInputFile:
        """Return the exact native ``pw.x`` input file."""


__all__ = ("QePwInputAssembler",)
