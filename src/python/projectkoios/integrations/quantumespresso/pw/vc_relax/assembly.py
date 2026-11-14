"""Assemble variable-cell Quantum ESPRESSO ``pw.x`` relaxation input."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.integrations.quantumespresso.pw.calculation import (
    QePwCalculationEnum,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.assembly import (
    QePwInputAssembler,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.cell import (
    QeCellDegreesOfFreedom,
    QeCellDynamics,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.ions import (
    QeIonDynamics,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.model import QePwInputFile
from projectkoios.integrations.quantumespresso.pw.relaxation.assembly import (
    assemble_relaxation_input_file,
)
from projectkoios.integrations.quantumespresso.pw.relaxation.options import (
    QeLatticeVectorRelaxationOptions,
)
from projectkoios.integrations.quantumespresso.pw.vc_relax.configuration import (
    QePwVcRelaxConfiguration,
)
from projectkoios.simulations.dft.pw.relaxation.base import (
    PwDftCellRelaxationMode,
    PwDftRelaxationScope,
)
from projectkoios.simulations.dft.pw.relaxation.specification import (
    PwDftRelaxationSpecification,
)
from projectkoios.simulations.structure import StructureResolution


@dataclass(frozen=True, slots=True)
class QePwVcRelaxInputAssembler(QePwInputAssembler):
    """Assemble variable-cell relaxation with explicit ``&CELL`` controls."""

    specification: PwDftRelaxationSpecification
    structure: StructureResolution
    configuration: QePwVcRelaxConfiguration

    def __post_init__(self) -> None:
        if type(self.specification) is not PwDftRelaxationSpecification:
            raise TypeError("specification must be a PwDftRelaxationSpecification")
        if type(self.structure) is not StructureResolution:
            raise TypeError("structure must be a StructureResolution")
        if type(self.configuration) is not QePwVcRelaxConfiguration:
            raise TypeError("configuration must be a QePwVcRelaxConfiguration")

    @property
    def lattice_vector_options(self) -> QeLatticeVectorRelaxationOptions:
        """Return explicit native cell controls after scope validation."""
        convergence = self.specification.ionic_convergence
        if (
            convergence.target_pressure_kbar is None
            or convergence.pressure_tolerance_kbar is None
        ):
            raise ValueError("vc-relax requires target and convergence pressure")
        return QeLatticeVectorRelaxationOptions(
            dynamics=self.configuration.cell_dynamics,
            degrees_of_freedom=self.configuration.cell_degrees_of_freedom,
            target_pressure_kbar=convergence.target_pressure_kbar,
            pressure_tolerance_kbar=convergence.pressure_tolerance_kbar,
        )

    def assemble(self) -> QePwInputFile:
        """Return exact native QE ``vc-relax`` input."""
        specification = self.specification
        if specification.scope is not PwDftRelaxationScope.ATOMIC_POSITIONS_AND_CELL:
            raise ValueError("vc-relax requires atomic-positions-and-cell scope")
        convergence = specification.ionic_convergence
        if (
            convergence.target_pressure_kbar is None
            or convergence.pressure_tolerance_kbar is None
        ):
            raise ValueError("vc-relax requires target and convergence pressure")
        self._validate_native_policy()
        configuration = self.configuration
        expected_cell_dofree = {
            PwDftCellRelaxationMode.VOLUME_ONLY: QeCellDegreesOfFreedom.VOLUME,
            PwDftCellRelaxationMode.SHAPE_AT_FIXED_VOLUME: QeCellDegreesOfFreedom.SHAPE,
            PwDftCellRelaxationMode.UNRESTRICTED_VECTORS: QeCellDegreesOfFreedom.ALL,
        }.get(specification.degrees_of_freedom.cell_mode)
        if expected_cell_dofree is None:
            raise NotImplementedError(
                "QE selected-component cell relaxation is not implemented"
            )
        if configuration.cell_degrees_of_freedom is not expected_cell_dofree:
            raise ValueError(
                "QE cell degrees of freedom must match the neutral specification"
            )
        return assemble_relaxation_input_file(
            specification,
            self.structure,
            configuration,
            calculation=QePwCalculationEnum.VC_RELAX,
            lattice_vector_options=self.lattice_vector_options,
        )

    def _validate_native_policy(self) -> None:
        configuration = self.configuration
        configuration.cell_dynamics.require_implemented()
        if configuration.ion_dynamics is QeIonDynamics.FIRE:
            raise ValueError("ion_dynamics='fire' is invalid for vc-relax")
        if configuration.cell_dynamics is QeCellDynamics.NONE:
            raise ValueError("cell_dynamics='none' does not relax the requested cell")
        if configuration.cell_degrees_of_freedom is QeCellDegreesOfFreedom.IBRAV:
            raise ValueError("cell_dofree='ibrav' is incompatible with ibrav=0")
        valid_pairs = {
            QeCellDynamics.BFGS: QeIonDynamics.BFGS,
            QeCellDynamics.DAMPED_PARRINELLO_RAHMAN: QeIonDynamics.DAMP,
            QeCellDynamics.DAMPED_WENTZCOVITCH: QeIonDynamics.DAMP,
        }
        if (
            valid_pairs.get(configuration.cell_dynamics)
            is not configuration.ion_dynamics
        ):
            raise ValueError("QE ion and cell dynamics declarations are incompatible")


__all__ = ("QePwVcRelaxInputAssembler",)
