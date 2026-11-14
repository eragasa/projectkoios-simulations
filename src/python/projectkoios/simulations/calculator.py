"""Closed identities for source-controlled calculator integrations."""

from projectkoios.simulations.typing import StrWireEnum


class CalculatorIntegrationEnum(StrWireEnum):
    """Select one reviewed calculator integration."""

    QUANTUM_ESPRESSO = "quantum-espresso"
    VASP = "vasp"
    ABINIT = "abinit"


__all__ = ("CalculatorIntegrationEnum",)
