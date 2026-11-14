"""Immutable VASP-native policy used when preparing common SCF intent."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue
from projectkoios.simulations.typing import StrWireEnum


class VaspNonlocalProjectorEvaluationSpace(StrWireEnum):
    """Select where VASP evaluates its nonlocal projector functions."""

    RECIPROCAL_SPACE = "reciprocal-space"
    REAL_SPACE = "real-space"


@dataclass(frozen=True, slots=True)
class VaspPwScfConfiguration(BaseTypedRecord):
    """Declare VASP electronic controls not implied by common SCF intent.

    Integer controls require built-in ``int`` values, excluding booleans. Energy
    controls require finite built-in ``float`` values in eV; nonfinite values,
    including overflow to infinity before construction, are rejected. No numeric
    coercion is performed. Labels and the native algorithm require built-in
    strings. Invalid scalar types raise ``TypeError``; invalid ranges raise
    ``ValueError``.
    """

    system_label: str = "Plane-wave DFT SCF"
    poscar_comment: str = "Plane-wave DFT SCF"
    algorithm: str = "Normal"
    maximum_electronic_steps: int = 60
    electronic_tolerance_ev: float = 1.0e-6
    smearing_method: int = 0
    smearing_width_ev: float = 0.05
    nonlocal_projector_evaluation_space: VaspNonlocalProjectorEvaluationSpace = (
        VaspNonlocalProjectorEvaluationSpace.RECIPROCAL_SPACE
    )

    def __post_init__(self) -> None:
        for text_label, text_value in (
            ("system_label", self.system_label),
            ("poscar_comment", self.poscar_comment),
            ("algorithm", self.algorithm),
        ):
            if type(text_value) is not str:
                raise TypeError(f"{text_label} must be a built-in string")
            if not text_value or text_value != text_value.strip():
                raise ValueError(f"{text_label} must be nonempty and stripped")
        for integer_label, integer_value in (
            ("maximum_electronic_steps", self.maximum_electronic_steps),
            ("smearing_method", self.smearing_method),
        ):
            if type(integer_value) is not int:
                raise TypeError(f"{integer_label} must be a built-in integer")
        for energy_label, energy_value in (
            ("electronic_tolerance_ev", self.electronic_tolerance_ev),
            ("smearing_width_ev", self.smearing_width_ev),
        ):
            if type(energy_value) is not float:
                raise TypeError(f"{energy_label} must be a built-in float")
        if self.maximum_electronic_steps <= 0:
            raise ValueError("maximum_electronic_steps must be positive")
        if (
            not math.isfinite(self.electronic_tolerance_ev)
            or self.electronic_tolerance_ev <= 0.0
        ):
            raise ValueError("electronic_tolerance_ev must be positive and finite")
        if not math.isfinite(self.smearing_width_ev) or self.smearing_width_ev < 0.0:
            raise ValueError("smearing_width_ev must be nonnegative and finite")
        if (
            type(self.nonlocal_projector_evaluation_space)
            is not VaspNonlocalProjectorEvaluationSpace
        ):
            raise TypeError(
                "nonlocal_projector_evaluation_space must be a "
                "VaspNonlocalProjectorEvaluationSpace"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "algorithm": self.algorithm,
            "electronic_tolerance_ev": self.electronic_tolerance_ev,
            "maximum_electronic_steps": self.maximum_electronic_steps,
            "nonlocal_projector_evaluation_space": (
                self.nonlocal_projector_evaluation_space.to_wire()
            ),
            "poscar_comment": self.poscar_comment,
            "smearing_method": self.smearing_method,
            "smearing_width_ev": self.smearing_width_ev,
            "system_label": self.system_label,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        expected = {
            "algorithm",
            "electronic_tolerance_ev",
            "maximum_electronic_steps",
            "nonlocal_projector_evaluation_space",
            "poscar_comment",
            "smearing_method",
            "smearing_width_ev",
            "system_label",
        }
        if set(values) != expected:
            raise ValueError("VASP SCF configuration fields do not match")
        algorithm = values["algorithm"]
        electronic_tolerance_ev = values["electronic_tolerance_ev"]
        maximum_electronic_steps = values["maximum_electronic_steps"]
        nonlocal_projector_evaluation_space = values[
            "nonlocal_projector_evaluation_space"
        ]
        poscar_comment = values["poscar_comment"]
        smearing_method = values["smearing_method"]
        smearing_width_ev = values["smearing_width_ev"]
        system_label = values["system_label"]
        if type(algorithm) is not str:
            raise TypeError("algorithm must be a built-in string")
        if type(poscar_comment) is not str:
            raise TypeError("poscar_comment must be a built-in string")
        if type(system_label) is not str:
            raise TypeError("system_label must be a built-in string")
        if type(maximum_electronic_steps) is not int:
            raise TypeError("maximum_electronic_steps must be a built-in integer")
        if type(smearing_method) is not int:
            raise TypeError("smearing_method must be a built-in integer")
        if type(electronic_tolerance_ev) is not float:
            raise TypeError("electronic_tolerance_ev must be a built-in float")
        if type(smearing_width_ev) is not float:
            raise TypeError("smearing_width_ev must be a built-in float")
        if type(nonlocal_projector_evaluation_space) is not str:
            raise TypeError(
                "nonlocal_projector_evaluation_space must be a built-in string"
            )
        return cls(
            system_label=system_label,
            poscar_comment=poscar_comment,
            algorithm=algorithm,
            maximum_electronic_steps=maximum_electronic_steps,
            electronic_tolerance_ev=electronic_tolerance_ev,
            smearing_method=smearing_method,
            smearing_width_ev=smearing_width_ev,
            nonlocal_projector_evaluation_space=(
                VaspNonlocalProjectorEvaluationSpace.from_wire(
                    nonlocal_projector_evaluation_space
                )
            ),
        )
