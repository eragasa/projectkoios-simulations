"""Closed exchange-correlation identities used by maintained DFT workflows."""

from projectkoios.simulations.typing import StrWireEnum


class DftXcFunctionalEnum(StrWireEnum):
    """Identify an exchange-correlation functional with maintained use cases."""

    PBE = "pbe"


__all__ = ("DftXcFunctionalEnum",)
