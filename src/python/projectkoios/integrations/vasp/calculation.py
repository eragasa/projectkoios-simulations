"""Assemble qualified VASP INCAR controls for one declared calculation mode."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from projectkoios.integrations.vasp.ibrion import VaspIbrion
from projectkoios.integrations.vasp.incar import IncarAssignment, IncarFile
from projectkoios.simulations.dft.pw.settings import AlignmentKind
from projectkoios.simulations.typing import StrWireEnum

IBRION_DOCUMENTATION_URL = "https://vasp.at/wiki/IBRION"
ICHARG_DOCUMENTATION_URL = "https://vasp.at/wiki/ICHARG"
ISIF_DOCUMENTATION_URL = "https://vasp.at/wiki/ISIF"
NSW_DOCUMENTATION_URL = "https://vasp.at/wiki/NSW"


class VaspCalculationEnum(StrWireEnum):
    """Name calculation modes interpreted by the VASP integration."""

    SCF = "scf"
    NSCF = "nscf"
    BANDS = "bands"
    RELAX = "relax"
    MD = "md"
    VC_RELAX = "vc-relax"
    VC_MD = "vc-md"


@dataclass(frozen=True, slots=True)
class VaspCalculationDefinition:
    """Map one VASP calculation enum to exact controls and qualifications."""

    assignments: tuple[tuple[str, str], ...]
    alignment: AlignmentKind
    required_inputs: tuple[str, ...]
    qualification: str

    def __post_init__(self) -> None:
        if type(self.assignments) is not tuple or not self.assignments:
            raise ValueError("assignments must be a nonempty tuple")
        if any(
            type(assignment) is not tuple
            or len(assignment) != 2
            or any(type(value) is not str or not value for value in assignment)
            for assignment in self.assignments
        ):
            raise ValueError("assignments must contain nonempty string pairs")
        if type(self.alignment) is not AlignmentKind:
            raise TypeError("alignment must be an AlignmentKind")
        if type(self.required_inputs) is not tuple or any(
            type(required_input) is not str or not required_input
            for required_input in self.required_inputs
        ):
            raise ValueError("required_inputs must contain nonempty strings")
        if (
            type(self.qualification) is not str
            or not self.qualification
            or self.qualification != self.qualification.strip()
        ):
            raise ValueError("qualification must be nonempty and stripped")


@dataclass(frozen=True, slots=True)
class VaspCalculationAssembly:
    """Return assembled INCAR fields with fidelity and unresolved requirements."""

    input_file: IncarFile
    alignment: AlignmentKind
    required_inputs: tuple[str, ...]
    qualification: str

    def __post_init__(self) -> None:
        if type(self.input_file) is not IncarFile:
            raise TypeError("input_file must be an IncarFile")
        if type(self.alignment) is not AlignmentKind:
            raise TypeError("alignment must be an AlignmentKind")
        if type(self.required_inputs) is not tuple or any(
            type(required_input) is not str or not required_input
            for required_input in self.required_inputs
        ):
            raise ValueError("required_inputs must contain nonempty strings")
        if (
            type(self.qualification) is not str
            or not self.qualification
            or self.qualification != self.qualification.strip()
        ):
            raise ValueError("qualification must be nonempty and stripped")

    @property
    def is_complete(self) -> bool:
        """Return whether this assembly has no unresolved input requirements."""
        return not self.required_inputs


@dataclass(frozen=True, slots=True)
class VaspCalculationAssembler:
    """Assemble VASP controls for one explicitly selected calculation enum."""

    calculation: VaspCalculationEnum

    def __post_init__(self) -> None:
        if type(self.calculation) is not VaspCalculationEnum:
            raise TypeError("calculation must be a VaspCalculationEnum")

    def assemble(self) -> VaspCalculationAssembly:
        """Return deterministic INCAR fields without concealing missing policy."""
        definition = VASP_CALCULATION_DEFINITION_BY_ENUM[self.calculation]
        return VaspCalculationAssembly(
            input_file=IncarFile(
                assignments=tuple(
                    IncarAssignment(tag=tag, value=value)
                    for tag, value in definition.assignments
                )
            ),
            alignment=definition.alignment,
            required_inputs=definition.required_inputs,
            qualification=definition.qualification,
        )


VASP_CALCULATION_DEFINITION_BY_ENUM: Mapping[
    VaspCalculationEnum, VaspCalculationDefinition
] = MappingProxyType(
    {
        VaspCalculationEnum.SCF: VaspCalculationDefinition(
            assignments=(("IBRION", str(VaspIbrion.no_update.value)), ("NSW", "0")),
            alignment=AlignmentKind.conditional,
            required_inputs=(),
            qualification=(
                "This selects a static ionic calculation; electronic, k-point, and "
                "restart settings still determine the complete VASP calculation."
            ),
        ),
        VaspCalculationEnum.NSCF: VaspCalculationDefinition(
            assignments=(
                ("IBRION", str(VaspIbrion.no_update.value)),
                ("NSW", "0"),
                ("ICHARG", "11"),
            ),
            alignment=AlignmentKind.conditional,
            required_inputs=("self-consistent CHGCAR",),
            qualification=(
                "ICHARG=11 keeps the charge density fixed and requires a compatible "
                "self-consistent CHGCAR from an earlier calculation."
            ),
        ),
        VaspCalculationEnum.BANDS: VaspCalculationDefinition(
            assignments=(
                ("IBRION", str(VaspIbrion.no_update.value)),
                ("NSW", "0"),
                ("ICHARG", "11"),
            ),
            alignment=AlignmentKind.conditional,
            required_inputs=("self-consistent CHGCAR", "band-path KPOINTS"),
            qualification=(
                "A VASP band calculation requires both a compatible self-consistent "
                "CHGCAR and an independently specified band-path KPOINTS file."
            ),
        ),
        VaspCalculationEnum.RELAX: VaspCalculationDefinition(
            assignments=(
                ("IBRION", str(VaspIbrion.conjugate_gradient.value)),
                ("ISIF", "2"),
            ),
            alignment=AlignmentKind.approximate,
            required_inputs=("INCAR.NSW",),
            qualification=(
                "IBRION=2 selects conjugate-gradient optimization and ISIF=2 varies "
                "ionic positions only; the operator must choose the ionic-step budget."
            ),
        ),
        VaspCalculationEnum.MD: VaspCalculationDefinition(
            assignments=(("IBRION", str(VaspIbrion.molecular_dynamics.value)),),
            alignment=AlignmentKind.conditional,
            required_inputs=(
                "INCAR.NSW",
                "INCAR.POTIM",
                "VASP molecular-dynamics ensemble policy",
            ),
            qualification=(
                "IBRION=0 selects molecular dynamics but does not choose its duration, "
                "time step, integrator, thermostat, or ensemble."
            ),
        ),
        VaspCalculationEnum.VC_RELAX: VaspCalculationDefinition(
            assignments=(
                ("IBRION", str(VaspIbrion.conjugate_gradient.value)),
                ("ISIF", "3"),
            ),
            alignment=AlignmentKind.approximate,
            required_inputs=("INCAR.NSW",),
            qualification=(
                "IBRION=2 and ISIF=3 vary positions, cell shape, and volume; the "
                "operator must choose the ionic-step budget and convergence policy."
            ),
        ),
        VaspCalculationEnum.VC_MD: VaspCalculationDefinition(
            assignments=(
                ("IBRION", str(VaspIbrion.molecular_dynamics.value)),
                ("ISIF", "3"),
            ),
            alignment=AlignmentKind.conditional,
            required_inputs=(
                "INCAR.NSW",
                "INCAR.POTIM",
                "VASP variable-cell molecular-dynamics ensemble policy",
            ),
            qualification=(
                "IBRION=0 and ISIF=3 expose molecular dynamics with variable cell "
                "degrees of freedom but do not choose a valid ensemble or integration "
                "policy."
            ),
        ),
    }
)


__all__ = (
    "VASP_CALCULATION_DEFINITION_BY_ENUM",
    "VaspCalculationAssembler",
    "VaspCalculationAssembly",
    "VaspCalculationDefinition",
    "VaspCalculationEnum",
)
