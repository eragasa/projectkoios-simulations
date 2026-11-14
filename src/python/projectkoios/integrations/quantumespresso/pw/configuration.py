"""Shared explicit configuration for constructing Quantum ESPRESSO ``pw.x`` input."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.integrations.quantumespresso.pw.inputfile.base import (
    QeAtomicSpecies,
)
from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue


@dataclass(frozen=True, slots=True)
class QePwConfiguration(BaseTypedRecord):
    """Declare native ``pw.x`` fields shared by maintained calculation modes."""

    species: tuple[QeAtomicSpecies, ...]
    charge_density_cutoff_ratio: float
    electronic_tolerance_ry: float
    electronic_atol_ry: float
    magnetic_moment_atol_mu_b: float
    prefix: str
    pseudo_dir: str
    outdir: str
    input_filename: str
    coordinate_precision: int

    def __post_init__(self) -> None:
        if type(self.species) is not tuple or not self.species:
            raise ValueError("species must be a nonempty tuple")
        if any(type(item) is not QeAtomicSpecies for item in self.species):
            raise TypeError("species must contain QeAtomicSpecies values")
        symbols = tuple(item.symbol for item in self.species)
        filenames = tuple(item.pseudopotential_filename for item in self.species)
        if len(symbols) != len(set(symbols)):
            raise ValueError("species symbols must be unique")
        if len(filenames) != len(set(filenames)):
            raise ValueError("pseudopotential filenames must be unique")
        for numeric_label, numeric_value in (
            ("charge_density_cutoff_ratio", self.charge_density_cutoff_ratio),
            ("electronic_tolerance_ry", self.electronic_tolerance_ry),
        ):
            if (
                type(numeric_value) is not float
                or not math.isfinite(numeric_value)
                or numeric_value <= 0.0
            ):
                raise ValueError(f"{numeric_label} must be positive and finite")
        if (
            type(self.electronic_atol_ry) is not float
            or not math.isfinite(self.electronic_atol_ry)
            or self.electronic_atol_ry < 0.0
        ):
            raise ValueError("electronic_atol_ry must be finite and nonnegative")
        if (
            type(self.magnetic_moment_atol_mu_b) is not float
            or not math.isfinite(self.magnetic_moment_atol_mu_b)
            or self.magnetic_moment_atol_mu_b < 0.0
        ):
            raise ValueError("magnetic_moment_atol_mu_b must be finite and nonnegative")
        for text_label, text_value in (
            ("prefix", self.prefix),
            ("pseudo_dir", self.pseudo_dir),
            ("outdir", self.outdir),
        ):
            if (
                type(text_value) is not str
                or not text_value
                or text_value != text_value.strip()
                or "'" in text_value
                or "\n" in text_value
                or "\r" in text_value
            ):
                raise ValueError(
                    f"{text_label} must be nonempty, stripped, and unquoted"
                )
        if (
            type(self.input_filename) is not str
            or not self.input_filename
            or self.input_filename in {".", ".."}
            or "/" in self.input_filename
            or "\\" in self.input_filename
        ):
            raise ValueError("input_filename must be a basename")
        if type(self.coordinate_precision) is not int or self.coordinate_precision <= 0:
            raise ValueError("coordinate_precision must be a positive integer")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "charge_density_cutoff_ratio": self.charge_density_cutoff_ratio,
            "coordinate_precision": self.coordinate_precision,
            "electronic_atol_ry": self.electronic_atol_ry,
            "electronic_tolerance_ry": self.electronic_tolerance_ry,
            "input_filename": self.input_filename,
            "magnetic_moment_atol_mu_b": self.magnetic_moment_atol_mu_b,
            "outdir": self.outdir,
            "prefix": self.prefix,
            "pseudo_dir": self.pseudo_dir,
            "species": tuple(item.to_dict() for item in self.species),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        expected = {
            "charge_density_cutoff_ratio",
            "coordinate_precision",
            "electronic_atol_ry",
            "electronic_tolerance_ry",
            "input_filename",
            "magnetic_moment_atol_mu_b",
            "outdir",
            "prefix",
            "pseudo_dir",
            "species",
        }
        if set(values) != expected:
            raise ValueError("QE pw.x configuration fields do not match")
        species = values["species"]
        if not isinstance(species, list):
            raise TypeError("species must be a list")
        typed_species: list[QeAtomicSpecies] = []
        for item in species:
            if not isinstance(item, Mapping):
                raise TypeError("species must contain mappings")
            typed_species.append(QeAtomicSpecies.from_dict(item))
        charge_density_cutoff_ratio = values["charge_density_cutoff_ratio"]
        coordinate_precision = values["coordinate_precision"]
        electronic_atol_ry = values["electronic_atol_ry"]
        electronic_tolerance_ry = values["electronic_tolerance_ry"]
        input_filename = values["input_filename"]
        magnetic_moment_atol_mu_b = values["magnetic_moment_atol_mu_b"]
        outdir = values["outdir"]
        prefix = values["prefix"]
        pseudo_dir = values["pseudo_dir"]
        if type(charge_density_cutoff_ratio) is not float:
            raise TypeError("charge_density_cutoff_ratio must be a built-in float")
        if type(coordinate_precision) is not int:
            raise TypeError("coordinate_precision must be a built-in integer")
        if type(electronic_atol_ry) is not float:
            raise TypeError("electronic_atol_ry must be a built-in float")
        if type(electronic_tolerance_ry) is not float:
            raise TypeError("electronic_tolerance_ry must be a built-in float")
        if type(input_filename) is not str:
            raise TypeError("input_filename must be a built-in string")
        if type(magnetic_moment_atol_mu_b) is not float:
            raise TypeError("magnetic_moment_atol_mu_b must be a built-in float")
        if type(outdir) is not str:
            raise TypeError("outdir must be a built-in string")
        if type(prefix) is not str:
            raise TypeError("prefix must be a built-in string")
        if type(pseudo_dir) is not str:
            raise TypeError("pseudo_dir must be a built-in string")
        return cls(
            species=tuple(typed_species),
            charge_density_cutoff_ratio=charge_density_cutoff_ratio,
            electronic_tolerance_ry=electronic_tolerance_ry,
            electronic_atol_ry=electronic_atol_ry,
            magnetic_moment_atol_mu_b=magnetic_moment_atol_mu_b,
            prefix=prefix,
            pseudo_dir=pseudo_dir,
            outdir=outdir,
            input_filename=input_filename,
            coordinate_precision=coordinate_precision,
        )


__all__ = ("QePwConfiguration",)
