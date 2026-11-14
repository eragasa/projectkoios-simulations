"""Prepare VASP input from calculator-neutral SCF intent."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from projectkoios.integrations.vasp.calculation import (
    VaspCalculationAssembler,
    VaspCalculationEnum,
)
from projectkoios.integrations.vasp.incar import (
    IncarAssignment,
    IncarFile,
    IncarWriter,
)
from projectkoios.integrations.vasp.kpoints import (
    VaspAutomaticKpointMesh,
    VaspKpointsWriter,
)
from projectkoios.integrations.vasp.poscar import (
    PoscarModel,
    PoscarWriter,
    UnitCellModel,
)
from projectkoios.integrations.vasp.pw_dft_scf.configuration import (
    VaspNonlocalProjectorEvaluationSpace,
    VaspPwScfConfiguration,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import (
    CalculatorExternalInputRequirement,
    CalculatorInputArtifact,
    CalculatorInputRecord,
)
from projectkoios.simulations.dft.electronic import DftOccupationMethod, DftSpinMode
from projectkoios.simulations.dft.pw.scf.request import PwDftScfRequest
from projectkoios.simulations.dft.pw.simulation import ResolvedPwDftSimulation
from projectkoios.simulations.library.codec import simulation_source_reference
from projectkoios.simulations.structure import StructureResolution


@dataclass(frozen=True, slots=True)
class VaspScfInputPreparer:
    """Compose maintained INCAR, KPOINTS, POSCAR, and calculation assemblers."""

    configuration: VaspPwScfConfiguration

    def prepare(
        self,
        request: PwDftScfRequest,
        structure: StructureResolution,
    ) -> CalculatorInputRecord:
        """Return exact text inputs while leaving POTCAR bytes external."""
        if type(request) is not PwDftScfRequest:
            raise TypeError("request must be a PwDftScfRequest")
        if type(structure) is not StructureResolution:
            raise TypeError("structure must be a StructureResolution")
        specification = request.specification
        simulation = specification.simulation
        if not simulation.pseudopotentials:
            raise ValueError("VASP translation requires an exact pseudopotential")
        if len(simulation.pseudopotentials) != 1:
            raise NotImplementedError(
                "VASP SCF translation supports one-species POTCAR input only"
            )
        if any(
            item.calculator is not CalculatorIntegrationEnum.VASP
            for item in simulation.pseudopotentials
        ):
            raise ValueError("VASP translation requires a VASP artifact")
        resolved = ResolvedPwDftSimulation(simulation=simulation, structure=structure)
        calculation = VaspCalculationAssembler(VaspCalculationEnum.SCF).assemble()
        config = self.configuration
        occupation_to_ismear = {
            DftOccupationMethod.GAUSSIAN: 0,
            DftOccupationMethod.FERMI_DIRAC: -1,
            DftOccupationMethod.METHFESSEL_PAXTON: 1,
        }
        expected_ismear = occupation_to_ismear.get(specification.occupation.method)
        if expected_ismear is None:
            raise NotImplementedError(
                "VASP SCF translation does not support this occupation method"
            )
        if config.smearing_method != expected_ismear:
            raise ValueError("VASP smearing method must match specification")
        if specification.occupation.smearing_width_ev is not None and (
            config.smearing_width_ev != specification.occupation.smearing_width_ev
        ):
            raise ValueError("VASP smearing width must match specification")
        if (
            config.electronic_tolerance_ev
            != specification.electronic_convergence.energy_tolerance_ev
            or config.maximum_electronic_steps
            != specification.electronic_convergence.maximum_electronic_iterations
        ):
            raise ValueError("VASP electronic convergence must match specification")
        # Current writer relies on VASP's enabled symmetry and time-reversal
        # reduction; explicit disablement needs a separately reviewed mapping.
        if not (
            specification.kpoint_sampling.use_spatial_symmetry
            and specification.kpoint_sampling.use_time_reversal
        ):
            raise NotImplementedError(
                "VASP SCF symmetry-reduction translation is not implemented"
            )
        if simulation.spin.mode not in {
            DftSpinMode.UNPOLARIZED,
            DftSpinMode.COLLINEAR,
        }:
            raise NotImplementedError(
                "VASP SCF translation supports only unpolarized and collinear spin"
            )
        spin_assignments: tuple[IncarAssignment, ...] = (
            IncarAssignment(
                "ISPIN",
                "2" if simulation.spin.mode is DftSpinMode.COLLINEAR else "1",
            ),
        )
        if simulation.spin.constrain_spin_channel_difference:
            spin_assignments += (
                IncarAssignment(
                    "NUPDOWN",
                    str(simulation.spin.spin_channel_electron_difference),
                ),
            )
        if simulation.spin.initial_site_magnetic_moments_mu_b:
            initial_moments = simulation.spin.initial_site_magnetic_moments_mu_b
            spin_assignments += (
                IncarAssignment(
                    "MAGMOM",
                    " ".join(_format_float(value) for value in initial_moments),
                ),
            )
        charge_assignments: tuple[IncarAssignment, ...] = ()
        if simulation.charge.delta_n_electrons != 0:
            if resolved.electron_count is None:
                raise ValueError(
                    "charged VASP SCF translation requires exact pseudopotentials"
                )
            charge_assignments = (
                IncarAssignment(
                    "NELECT", _format_float(float(resolved.electron_count))
                ),
            )
        incar = IncarFile(
            assignments=(
                IncarAssignment("SYSTEM", config.system_label),
                IncarAssignment("ISTART", "0"),
                IncarAssignment("ICHARG", "2"),
                IncarAssignment(
                    "ENCUT",
                    _format_float(specification.wavefunction_cutoff_ev),
                ),
                IncarAssignment("ALGO", config.algorithm),
                IncarAssignment("NELM", str(config.maximum_electronic_steps)),
                IncarAssignment("EDIFF", _format_float(config.electronic_tolerance_ev)),
                IncarAssignment("ISMEAR", str(config.smearing_method)),
                IncarAssignment("SIGMA", _format_float(config.smearing_width_ev)),
                *spin_assignments,
                *charge_assignments,
                IncarAssignment(
                    "LREAL",
                    {
                        VaspNonlocalProjectorEvaluationSpace.RECIPROCAL_SPACE: (
                            ".FALSE."
                        ),
                        VaspNonlocalProjectorEvaluationSpace.REAL_SPACE: ".TRUE.",
                    }[config.nonlocal_projector_evaluation_space],
                ),
                *calculation.input_file.assignments,
            )
        )
        poscar = PoscarModel(
            comment=config.poscar_comment,
            unit_cell_model=UnitCellModel(resolved.unit_cell),
        )
        kpoints = VaspAutomaticKpointMesh(
            mesh=specification.kpoint_sampling.mesh,
            shift=specification.kpoint_sampling.shift,
        )
        rendered = (
            ("incar", "INCAR", IncarWriter().render(incar).encode("ascii")),
            ("kpoints", "KPOINTS", VaspKpointsWriter().render(kpoints).encode("ascii")),
            ("poscar", "POSCAR", PoscarWriter().render(poscar).encode("ascii")),
        )
        source = simulation_source_reference(specification)
        return CalculatorInputRecord(
            input_id=f"{specification.simulation_id}.VASP.PreparedInput",
            schema_version=1,
            source=source,
            integration_id=CalculatorIntegrationEnum.VASP,
            calculator_name="VASP",
            calculator_version_constraint=">=6,<7",
            representation="vasp-static-scf-input-set",
            artifacts=tuple(
                CalculatorInputArtifact(
                    role=role,
                    filename=filename,
                    media_type="text/plain; charset=us-ascii",
                    content=content,
                    byte_size=len(content),
                    sha256=hashlib.sha256(content).hexdigest(),
                )
                for role, filename, content in rendered
            ),
            external_requirements=tuple(
                CalculatorExternalInputRequirement(
                    role="pseudopotential",
                    stable_id=f"{item.symbol}.{item.sha256}",
                    filename="POTCAR",
                    format="vasp-potcar",
                    byte_size=item.byte_size,
                    sha256=item.sha256,
                    provenance=f"canonical-simulation-specification:{source.sha256}",
                    element_symbol=item.symbol,
                )
                for item in simulation.pseudopotentials
            ),
            preparation_operation="projectkoios.vasp.pw.scf.prepare",
            preparation_version="1",
        )


def _format_float(value: float) -> str:
    return f"{value:.12g}".replace("e-0", "e-").replace("e+0", "e+")
