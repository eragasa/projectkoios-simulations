"""Typed Quantum ESPRESSO ``pw.x`` ``calculation`` selection."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

from projectkoios.integrations.quantumespresso.pw.calculation import (
    QePwCalculationEnum,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.base import (
    QeControlCard,
)


class QePwCalculationCard(QeControlCard):
    """Represent one typed ``calculation`` assignment in ``&CONTROL``."""

    __slots__ = ("calculation",)

    calculation: QePwCalculationEnum

    def __init__(
        self,
        calculation: QePwCalculationEnum = QePwCalculationEnum.SCF,
    ) -> None:
        if type(calculation) is not QePwCalculationEnum:
            raise TypeError("calculation must be a QePwCalculationEnum")
        QeControlCard.__init__(
            self,
            lines=(f"calculation = '{calculation.to_wire()}'",),
        )
        object.__setattr__(self, "calculation", calculation)

    def __setattr__(self, name: str, value: object) -> None:
        raise FrozenInstanceError(f"cannot assign to field {name!r}")


__all__ = ("QePwCalculationCard", "QePwCalculationEnum")
