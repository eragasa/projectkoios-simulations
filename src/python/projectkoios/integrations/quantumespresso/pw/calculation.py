"""Quantum ESPRESSO ``pw.x`` calculation vocabulary."""

from projectkoios.simulations.typing import StrWireEnum


class QePwCalculationEnum(StrWireEnum):
    """Represent documented values of the QE ``pw.x`` ``calculation`` variable."""

    SCF = "scf"
    NSCF = "nscf"
    BANDS = "bands"
    RELAX = "relax"
    MD = "md"
    VC_RELAX = "vc-relax"
    VC_MD = "vc-md"


__all__ = ("QePwCalculationEnum",)
