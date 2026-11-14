"""Bind qualified plane-wave DFT final-SCF observations to defect energies."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.simulations.calculator_input import CalculatorInputRecord
from projectkoios.simulations.defects import (
    DefectContentReference,
    DefectEnergyEvidence,
    DefectEnergyRole,
)
from projectkoios.simulations.dft.pw.scf.base import PwDftScfObservation
from projectkoios.simulations.dft.pw.scf.specification import PwDftScfSpecification
from projectkoios.simulations.dft.pw.simulation import ResolvedPwDftSimulation
from projectkoios.simulations.library.codec import simulation_source_reference


@dataclass(frozen=True, slots=True)
class PwDftDefectEnergyBinding:
    """Qualify one final SCF as method-neutral defect-energy evidence."""

    energy_id: str
    role: DefectEnergyRole
    specification: PwDftScfSpecification
    simulation: ResolvedPwDftSimulation
    calculator_input: CalculatorInputRecord
    observation: PwDftScfObservation
    structure: DefectContentReference
    calculation: DefectContentReference
    model_id: str
    qualification_id: str

    def __post_init__(self) -> None:
        for label, value in (
            ("energy_id", self.energy_id),
            ("model_id", self.model_id),
            ("qualification_id", self.qualification_id),
        ):
            if type(value) is not str or not value or value != value.strip():
                raise ValueError(f"{label} must be nonempty and stripped")
        if type(self.role) is not DefectEnergyRole:
            raise TypeError("role must be DefectEnergyRole")
        if type(self.specification) is not PwDftScfSpecification:
            raise TypeError("specification must be a PwDftScfSpecification")
        if type(self.simulation) is not ResolvedPwDftSimulation:
            raise TypeError("simulation must be ResolvedPwDftSimulation")
        if self.specification.simulation != self.simulation.simulation:
            raise ValueError(
                "specification and resolved simulation must declare identical intent"
            )
        if not self.simulation.simulation.pseudopotentials:
            raise ValueError(
                "DFT defect-energy binding requires exact pseudopotentials"
            )
        if type(self.calculator_input) is not CalculatorInputRecord:
            raise TypeError("calculator_input must be CalculatorInputRecord")
        if self.calculator_input.source != simulation_source_reference(
            self.specification
        ):
            raise ValueError(
                "calculator input must reference the exact bound SCF specification"
            )
        if type(self.observation) is not PwDftScfObservation:
            raise TypeError("observation must be PwDftScfObservation")
        if not self.observation.completed or not self.observation.converged:
            raise ValueError("defect-energy binding requires a completed converged SCF")
        if self.observation.atom_count != len(
            self.simulation.unit_cell.atomic_basis.atoms
        ):
            raise ValueError("observed atom count must match the simulation")
        if (
            self.observation.native_artifact.integration_id
            != self.calculator_input.integration_id
        ):
            raise ValueError(
                "observation and calculator input integration identities must match"
            )
        if type(self.structure) is not DefectContentReference:
            raise TypeError("structure must be DefectContentReference")
        if type(self.calculation) is not DefectContentReference:
            raise TypeError("calculation must be DefectContentReference")

    def to_energy_evidence(self) -> DefectEnergyEvidence:
        """Return method-neutral evidence after DFT-specific qualification."""
        return DefectEnergyEvidence(
            energy_id=self.energy_id,
            role=self.role,
            energy_ev=float(self.observation.total_energy_ev),
            atom_count=self.observation.atom_count,
            structure=self.structure,
            calculation=self.calculation,
            method_id="plane-wave-dft",
            model_id=self.model_id,
            qualification_id=self.qualification_id,
            final_single_point=True,
            completed=self.observation.completed,
            converged=self.observation.converged,
        )
