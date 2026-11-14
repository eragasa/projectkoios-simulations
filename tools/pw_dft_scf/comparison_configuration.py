"""Typed configuration records for plane-wave DFT SCF comparisons."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue
from projectkoios.simulations.workflows.pw_dft_scf.comparison import (
    PwDftScfEnergyAlignmentDeclaration,
)
from projectkoios.simulations.workflows.pw_dft_scf.convergence.comparison import (
    PwDftScfConvergenceTestKind,
)


@dataclass(frozen=True, slots=True)
class PwDftScfSingleComparisonConfiguration(BaseTypedRecord):
    """Declare one ordered comparison of two retained single-SCF calculations."""

    comparison_id: str
    input_alignment_id: str
    left_campaign: str
    right_campaign: str
    left_alignment: PwDftScfEnergyAlignmentDeclaration
    right_alignment: PwDftScfEnergyAlignmentDeclaration
    schema_version: int

    def __post_init__(self) -> None:
        for label, value in (
            ("comparison_id", self.comparison_id),
            ("input_alignment_id", self.input_alignment_id),
            ("left_campaign", self.left_campaign),
            ("right_campaign", self.right_campaign),
        ):
            if type(value) is not str:
                raise TypeError(f"{label} must be a built-in string")
            if not value or value != value.strip():
                raise ValueError(f"{label} must be nonempty and stripped")
        if Path(self.left_campaign).is_absolute():
            raise ValueError("left_campaign must be a relative reference")
        if Path(self.right_campaign).is_absolute():
            raise ValueError("right_campaign must be a relative reference")
        if type(self.left_alignment) is not PwDftScfEnergyAlignmentDeclaration:
            raise TypeError(
                "left_alignment must be a PwDftScfEnergyAlignmentDeclaration"
            )
        if type(self.right_alignment) is not PwDftScfEnergyAlignmentDeclaration:
            raise TypeError(
                "right_alignment must be a PwDftScfEnergyAlignmentDeclaration"
            )
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("schema_version must equal 1")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "comparison_id": self.comparison_id,
            "input_alignment_id": self.input_alignment_id,
            "left_alignment": self.left_alignment.to_dict(),
            "left_campaign": self.left_campaign,
            "right_alignment": self.right_alignment.to_dict(),
            "right_campaign": self.right_campaign,
            "schema_version": self.schema_version,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {
            "comparison_id",
            "input_alignment_id",
            "left_alignment",
            "left_campaign",
            "right_alignment",
            "right_campaign",
            "schema_version",
        }:
            raise ValueError("single-SCF comparison configuration fields do not match")
        comparison_id = values["comparison_id"]
        input_alignment_id = values["input_alignment_id"]
        left_alignment = values["left_alignment"]
        left_campaign = values["left_campaign"]
        right_alignment = values["right_alignment"]
        right_campaign = values["right_campaign"]
        schema_version = values["schema_version"]
        if type(comparison_id) is not str:
            raise TypeError("comparison_id must be a built-in string")
        if type(input_alignment_id) is not str:
            raise TypeError("input_alignment_id must be a built-in string")
        if not isinstance(left_alignment, Mapping):
            raise TypeError("left_alignment must be a mapping")
        if type(left_campaign) is not str:
            raise TypeError("left_campaign must be a built-in string")
        if not isinstance(right_alignment, Mapping):
            raise TypeError("right_alignment must be a mapping")
        if type(right_campaign) is not str:
            raise TypeError("right_campaign must be a built-in string")
        if type(schema_version) is not int:
            raise TypeError("schema_version must be a built-in integer")
        return cls(
            comparison_id=comparison_id,
            input_alignment_id=input_alignment_id,
            left_campaign=left_campaign,
            right_campaign=right_campaign,
            left_alignment=PwDftScfEnergyAlignmentDeclaration.from_dict(left_alignment),
            right_alignment=PwDftScfEnergyAlignmentDeclaration.from_dict(
                right_alignment
            ),
            schema_version=schema_version,
        )


@dataclass(frozen=True, slots=True)
class PwDftScfConvergenceComparisonConfiguration(BaseTypedRecord):
    """Declare one ordered comparison of two retained convergence campaigns."""

    comparison_id: str
    input_alignment_id: str
    kind: PwDftScfConvergenceTestKind
    left_campaign: str
    right_campaign: str
    schema_version: int

    def __post_init__(self) -> None:
        for label, value in (
            ("comparison_id", self.comparison_id),
            ("input_alignment_id", self.input_alignment_id),
            ("left_campaign", self.left_campaign),
            ("right_campaign", self.right_campaign),
        ):
            if type(value) is not str:
                raise TypeError(f"{label} must be a built-in string")
            if not value or value != value.strip():
                raise ValueError(f"{label} must be nonempty and stripped")
        if type(self.kind) is not PwDftScfConvergenceTestKind:
            raise TypeError("kind must be a PwDftScfConvergenceTestKind")
        if Path(self.left_campaign).is_absolute():
            raise ValueError("left_campaign must be a relative reference")
        if Path(self.right_campaign).is_absolute():
            raise ValueError("right_campaign must be a relative reference")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("schema_version must equal 1")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "comparison_id": self.comparison_id,
            "input_alignment_id": self.input_alignment_id,
            "kind": self.kind.to_wire(),
            "left_campaign": self.left_campaign,
            "right_campaign": self.right_campaign,
            "schema_version": self.schema_version,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {
            "comparison_id",
            "input_alignment_id",
            "kind",
            "left_campaign",
            "right_campaign",
            "schema_version",
        }:
            raise ValueError("convergence comparison configuration fields do not match")
        comparison_id = values["comparison_id"]
        input_alignment_id = values["input_alignment_id"]
        kind = values["kind"]
        left_campaign = values["left_campaign"]
        right_campaign = values["right_campaign"]
        schema_version = values["schema_version"]
        if type(comparison_id) is not str:
            raise TypeError("comparison_id must be a built-in string")
        if type(input_alignment_id) is not str:
            raise TypeError("input_alignment_id must be a built-in string")
        if type(kind) is not str:
            raise TypeError("kind must be a built-in string")
        if type(left_campaign) is not str:
            raise TypeError("left_campaign must be a built-in string")
        if type(right_campaign) is not str:
            raise TypeError("right_campaign must be a built-in string")
        if type(schema_version) is not int:
            raise TypeError("schema_version must be a built-in integer")
        return cls(
            comparison_id=comparison_id,
            input_alignment_id=input_alignment_id,
            kind=PwDftScfConvergenceTestKind.from_wire(kind),
            left_campaign=left_campaign,
            right_campaign=right_campaign,
            schema_version=schema_version,
        )
