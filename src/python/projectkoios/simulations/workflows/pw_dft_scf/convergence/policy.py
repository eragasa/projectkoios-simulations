"""Bounded calculator-neutral SCF convergence policy."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.simulations.dft.pw.scf.base import PwDftScfObject
from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue


@dataclass(frozen=True, slots=True)
class PwDftScfConvergencePolicy(PwDftScfObject, BaseTypedRecord):
    """Bound acceptance, adaptive increments, axis limits, and total work."""

    tolerance_mev_per_atom: float = 1.0
    required_consecutive_deltas: int = 2
    mesh_increment: int = 2
    cutoff_increment_ev: float = 50.0
    extension_steps: int = 2
    maximum_mesh_density: int = 20
    maximum_cutoff_ev: float = 1200.0
    maximum_grid_points: int = 80

    def __post_init__(self) -> None:
        values = (
            self.tolerance_mev_per_atom,
            self.required_consecutive_deltas,
            self.mesh_increment,
            self.cutoff_increment_ev,
            self.extension_steps,
            self.maximum_mesh_density,
            self.maximum_cutoff_ev,
            self.maximum_grid_points,
        )
        if any(value <= 0 for value in values) or not all(
            math.isfinite(float(value)) for value in values
        ):
            raise ValueError("convergence policy values must be positive and finite")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "cutoff_increment_ev": self.cutoff_increment_ev,
            "extension_steps": self.extension_steps,
            "maximum_cutoff_ev": self.maximum_cutoff_ev,
            "maximum_grid_points": self.maximum_grid_points,
            "maximum_mesh_density": self.maximum_mesh_density,
            "mesh_increment": self.mesh_increment,
            "required_consecutive_deltas": self.required_consecutive_deltas,
            "tolerance_mev_per_atom": self.tolerance_mev_per_atom,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        expected = {
            "cutoff_increment_ev",
            "extension_steps",
            "maximum_cutoff_ev",
            "maximum_grid_points",
            "maximum_mesh_density",
            "mesh_increment",
            "required_consecutive_deltas",
            "tolerance_mev_per_atom",
        }
        if set(values) != expected:
            raise ValueError("convergence policy fields do not match")
        tolerance_mev_per_atom = values["tolerance_mev_per_atom"]
        required_consecutive_deltas = values["required_consecutive_deltas"]
        mesh_increment = values["mesh_increment"]
        cutoff_increment_ev = values["cutoff_increment_ev"]
        extension_steps = values["extension_steps"]
        maximum_mesh_density = values["maximum_mesh_density"]
        maximum_cutoff_ev = values["maximum_cutoff_ev"]
        maximum_grid_points = values["maximum_grid_points"]
        if type(tolerance_mev_per_atom) is not float:
            raise TypeError("tolerance_mev_per_atom must be a built-in float")
        if type(required_consecutive_deltas) is not int:
            raise TypeError("required_consecutive_deltas must be a built-in integer")
        if type(mesh_increment) is not int:
            raise TypeError("mesh_increment must be a built-in integer")
        if type(cutoff_increment_ev) is not float:
            raise TypeError("cutoff_increment_ev must be a built-in float")
        if type(extension_steps) is not int:
            raise TypeError("extension_steps must be a built-in integer")
        if type(maximum_mesh_density) is not int:
            raise TypeError("maximum_mesh_density must be a built-in integer")
        if type(maximum_cutoff_ev) is not float:
            raise TypeError("maximum_cutoff_ev must be a built-in float")
        if type(maximum_grid_points) is not int:
            raise TypeError("maximum_grid_points must be a built-in integer")
        return cls(
            tolerance_mev_per_atom=tolerance_mev_per_atom,
            required_consecutive_deltas=required_consecutive_deltas,
            mesh_increment=mesh_increment,
            cutoff_increment_ev=cutoff_increment_ev,
            extension_steps=extension_steps,
            maximum_mesh_density=maximum_mesh_density,
            maximum_cutoff_ev=maximum_cutoff_ev,
            maximum_grid_points=maximum_grid_points,
        )
