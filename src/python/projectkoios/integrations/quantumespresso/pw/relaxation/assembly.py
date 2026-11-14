"""Shared component assembly for ``relax`` and ``vc-relax`` consumers."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from projectkoios.integrations.quantumespresso.pw.calculation import (
    QePwCalculationEnum,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.base import (
    QeAtomicPositionsCard,
    QeAtomicSpeciesCard,
    QeCard,
    QeCellCard,
    QeCellParametersCard,
    QeElectronsCard,
    QeIonsCard,
    QeKpointsCard,
    QeSystemCard,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.model import (
    ControlBlock,
    PwInputWriter,
    QePwInputFile,
)
from projectkoios.integrations.quantumespresso.pw.relax.configuration import (
    QePwRelaxConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.relaxation.options import (
    QeIonicRelaxationOptions,
    QeLatticeVectorRelaxationOptions,
)
from projectkoios.physkit.units import ModelSystemUnitConverter, PhysicalUnit
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import (
    CalculatorExternalInputRequirement,
    CalculatorInputArtifact,
    CalculatorInputRecord,
)
from projectkoios.simulations.dft.electronic import DftOccupationMethod, DftSpinMode
from projectkoios.simulations.dft.pw.relaxation.specification import (
    PwDftRelaxationSpecification,
)
from projectkoios.simulations.dft.pw.simulation import ResolvedPwDftSimulation
from projectkoios.simulations.library.codec import simulation_source_reference
from projectkoios.simulations.structure import StructureResolution


def assemble_relaxation_input_file(
    specification: PwDftRelaxationSpecification,
    structure: StructureResolution,
    configuration: QePwRelaxConfiguration,
    *,
    calculation: QePwCalculationEnum,
    lattice_vector_options: QeLatticeVectorRelaxationOptions | None,
) -> QePwInputFile:
    """Assemble exact native relaxation input without preparing execution artifacts."""
    if type(specification) is not PwDftRelaxationSpecification:
        raise TypeError("specification must be a PwDftRelaxationSpecification")
    if type(structure) is not StructureResolution:
        raise TypeError("structure must be a StructureResolution")
    if not isinstance(configuration, QePwRelaxConfiguration):
        raise TypeError("configuration must inherit from QePwRelaxConfiguration")
    if type(calculation) is not QePwCalculationEnum:
        raise TypeError("calculation must be a QePwCalculationEnum")
    if calculation not in {
        QePwCalculationEnum.RELAX,
        QePwCalculationEnum.VC_RELAX,
    }:
        raise ValueError("calculation must be a QE relaxation calculation")
    if calculation is QePwCalculationEnum.RELAX and lattice_vector_options is not None:
        raise ValueError("relax must not declare lattice-vector options")
    if calculation is QePwCalculationEnum.VC_RELAX and (
        type(lattice_vector_options) is not QeLatticeVectorRelaxationOptions
    ):
        raise TypeError("vc-relax requires lattice-vector relaxation options")
    simulation = specification.simulation
    resolved = ResolvedPwDftSimulation(simulation=simulation, structure=structure)
    atoms = resolved.unit_cell.atomic_basis.atoms
    if {atom.symbol for atom in atoms} != {
        item.symbol for item in configuration.species
    }:
        raise ValueError("QE species must exactly match the unit cell")
    if not simulation.pseudopotentials:
        raise ValueError("QE translation requires exact bound pseudopotentials")
    if any(
        item.calculator is not CalculatorIntegrationEnum.QUANTUM_ESPRESSO
        for item in simulation.pseudopotentials
    ):
        raise ValueError("QE translation requires Quantum ESPRESSO artifacts")
    configured_filenames = {
        item.symbol: item.pseudopotential_filename for item in configuration.species
    }
    bound_filenames = {
        item.symbol: item.filename for item in simulation.pseudopotentials
    }
    if configured_filenames != bound_filenames:
        raise ValueError(
            "QE configuration must match exact bound pseudopotential filenames"
        )
    if simulation.spin.mode not in {
        DftSpinMode.UNPOLARIZED,
        DftSpinMode.COLLINEAR,
    }:
        raise NotImplementedError(
            "QE relaxation translation supports only unpolarized and collinear spin"
        )
    if simulation.spin.initial_site_magnetic_moments_mu_b:
        raise NotImplementedError(
            "QE relaxation translation of site-resolved initial moments is not "
            "implemented"
        )
    # Maintained QE relaxation rendering currently exposes only fixed
    # occupations; unsupported intent fails closed.
    if specification.occupation.method is not DftOccupationMethod.FIXED:
        raise NotImplementedError(
            "QE relaxation smearing translation is not implemented"
        )
    neutral_electronic_tolerance_ry = (
        specification.electronic_convergence.energy_tolerance_ev
        * _conversion_factor("eV", "Ry")
    )
    if (
        abs(neutral_electronic_tolerance_ry - configuration.electronic_tolerance_ry)
        > configuration.electronic_atol_ry
    ):
        raise ValueError(
            "QE configuration electronic tolerance must match specification"
        )

    cutoff_ry = specification.wavefunction_cutoff_ev * _conversion_factor("eV", "Ry")
    convergence = specification.ionic_convergence
    energy_tolerance_ry = convergence.total_energy_tolerance_ev * _conversion_factor(
        "eV", "Ry"
    )
    force_tolerance_ry_per_bohr = (
        convergence.force_tolerance_ev_per_angstrom
        * _conversion_factor("eV/angstrom", "Ry/bohr")
    )
    ionic_options = QeIonicRelaxationOptions(
        dynamics=configuration.ion_dynamics,
        maximum_steps=convergence.maximum_ionic_steps,
        total_energy_tolerance_ry=energy_tolerance_ry,
        force_tolerance_ry_per_bohr=force_tolerance_ry_per_bohr,
    )
    control_block = ControlBlock(
        calculation=calculation,
        prefix=configuration.prefix,
        pseudo_dir=configuration.pseudo_dir,
        outdir=configuration.outdir,
        maximum_steps=ionic_options.maximum_steps,
        total_energy_tolerance_ry=ionic_options.total_energy_tolerance_ry,
        force_tolerance_ry_per_bohr=ionic_options.force_tolerance_ry_per_bohr,
        print_forces=True,
        print_stress=True,
    )
    system_card = _build_relaxation_system_card(
        atom_count=len(atoms),
        species_count=len(configuration.species),
        wavefunction_cutoff_ry=cutoff_ry,
        charge_density_cutoff_ratio=configuration.charge_density_cutoff_ratio,
        charge_state=simulation.charge.charge_state,
        spin_mode=simulation.spin.mode,
        constrain_spin_channel_difference=(
            simulation.spin.constrain_spin_channel_difference
        ),
        spin_channel_electron_difference=(
            simulation.spin.spin_channel_electron_difference
        ),
        use_spatial_symmetry=specification.kpoint_sampling.use_spatial_symmetry,
        use_time_reversal=specification.kpoint_sampling.use_time_reversal,
    )
    electrons_card = _build_relaxation_electrons_card(
        configuration.electronic_tolerance_ry,
        specification.electronic_convergence.maximum_electronic_iterations,
    )
    ions_card = _build_relaxation_ions_card(ionic_options)
    cell_card = (
        None
        if lattice_vector_options is None
        else _build_lattice_vector_relaxation_card(lattice_vector_options)
    )
    atomic_species_card = _build_relaxation_atomic_species_card(configuration)
    kpoints_card = _build_relaxation_kpoints_card(specification)
    cell_parameters_card = _build_relaxation_cell_parameters_card(
        resolved,
        precision=configuration.coordinate_precision,
    )
    atomic_positions_card = _build_relaxation_atomic_positions_card(
        resolved,
        precision=configuration.coordinate_precision,
    )
    components: list[QeCard] = [
        system_card,
        electrons_card,
        ions_card,
    ]
    if cell_card is not None:
        components.append(cell_card)
    components.extend(
        (
            atomic_species_card,
            kpoints_card,
            cell_parameters_card,
            atomic_positions_card,
        )
    )
    card_order = {
        "ATOMIC_SPECIES": 0,
        "CELL_PARAMETERS": 1,
        "ATOMIC_POSITIONS": 2,
        "K_POINTS": 3,
    }
    groups = tuple(component.to_input_group() for component in components)
    namelists = tuple(group for group in groups if group.kind == "namelist")
    cards = tuple(
        sorted(
            (group for group in groups if group.kind == "card"),
            key=lambda group: card_order[group.tag.split(maxsplit=1)[0]],
        )
    )
    return QePwInputFile(
        control_block=control_block,
        unit_cell=resolved.unit_cell,
        groups=(*namelists, *cards),
    )


@dataclass(frozen=True, slots=True)
class QePwRelaxationInputPreparer:
    """Prepare one assembled relaxation input for calculator execution."""

    specification: PwDftRelaxationSpecification
    input_file: QePwInputFile
    configuration: QePwRelaxConfiguration
    lattice_vector_options: QeLatticeVectorRelaxationOptions | None

    def __post_init__(self) -> None:
        if type(self.specification) is not PwDftRelaxationSpecification:
            raise TypeError("specification must be a PwDftRelaxationSpecification")
        if type(self.input_file) is not QePwInputFile:
            raise TypeError("input_file must be a QePwInputFile")
        if not isinstance(self.configuration, QePwRelaxConfiguration):
            raise TypeError("configuration must inherit from QePwRelaxConfiguration")
        calculation = self.input_file.control_block.calculation
        if calculation is QePwCalculationEnum.RELAX:
            if self.lattice_vector_options is not None:
                raise ValueError("relax must not declare lattice-vector options")
        elif calculation is QePwCalculationEnum.VC_RELAX:
            if (
                type(self.lattice_vector_options)
                is not QeLatticeVectorRelaxationOptions
            ):
                raise TypeError("vc-relax requires lattice-vector relaxation options")
        else:
            raise ValueError("input_file must contain a QE relaxation calculation")
        control_block = self.input_file.control_block
        for label, declared, configured in (
            ("prefix", control_block.prefix, self.configuration.prefix),
            ("pseudo_dir", control_block.pseudo_dir, self.configuration.pseudo_dir),
            ("outdir", control_block.outdir, self.configuration.outdir),
        ):
            if declared != configured:
                raise ValueError(f"input_file {label} disagrees with configuration")

    def prepare(self) -> CalculatorInputRecord:
        """Render the native input and bind external execution requirements."""
        specification = self.specification
        input_file = self.input_file
        configuration = self.configuration
        simulation = specification.simulation
        rendered_content = PwInputWriter().render(input_file).encode("ascii")
        source = simulation_source_reference(specification)
        return CalculatorInputRecord(
            input_id=(
                f"{specification.simulation_id}.QuantumEspresso.Relaxation.PreparedInput"
            ),
            schema_version=1,
            source=source,
            integration_id=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
            calculator_name="Quantum ESPRESSO pw.x",
            calculator_version_constraint=">=7.5,<8",
            representation="quantum-espresso-pw-input",
            artifacts=(
                CalculatorInputArtifact(
                    role="primary-input",
                    filename=configuration.input_filename,
                    media_type="text/plain; charset=us-ascii",
                    content=rendered_content,
                    byte_size=len(rendered_content),
                    sha256=hashlib.sha256(rendered_content).hexdigest(),
                ),
            ),
            external_requirements=tuple(
                CalculatorExternalInputRequirement(
                    role="pseudopotential",
                    stable_id=f"{item.symbol}.{item.sha256}",
                    filename=item.filename,
                    format="upf",
                    byte_size=item.byte_size,
                    sha256=item.sha256,
                    provenance=f"canonical-simulation-specification:{source.sha256}",
                    element_symbol=item.symbol,
                )
                for item in simulation.pseudopotentials
            ),
            preparation_operation="projectkoios.qe.pw.relaxation.prepare",
            preparation_version="1",
        )


def _build_relaxation_system_card(
    *,
    atom_count: int,
    species_count: int,
    wavefunction_cutoff_ry: float,
    charge_density_cutoff_ratio: float,
    charge_state: int,
    spin_mode: DftSpinMode,
    constrain_spin_channel_difference: bool,
    spin_channel_electron_difference: int,
    use_spatial_symmetry: bool,
    use_time_reversal: bool,
) -> QeSystemCard:
    electronic_lines: tuple[str, ...] = ()
    if charge_state != 0:
        electronic_lines += (f"tot_charge = {charge_state}",)
    if spin_mode is DftSpinMode.COLLINEAR:
        electronic_lines += ("nspin = 2",)
        if constrain_spin_channel_difference:
            electronic_lines += (
                f"tot_magnetization = {spin_channel_electron_difference}",
            )
    symmetry_lines: tuple[str, ...] = ()
    if not use_spatial_symmetry:
        symmetry_lines += ("nosym = .true.",)
    if not use_time_reversal:
        symmetry_lines += ("noinv = .true.",)
    return QeSystemCard(
        lines=(
            "ibrav = 0",
            f"nat = {atom_count}",
            f"ntyp = {species_count}",
            f"ecutwfc = {wavefunction_cutoff_ry:.10f}",
            f"ecutrho = {wavefunction_cutoff_ry * charge_density_cutoff_ratio:.10f}",
            "occupations = 'fixed'",
            *symmetry_lines,
            *electronic_lines,
        )
    )


def _build_relaxation_electrons_card(
    tolerance_ry: float,
    maximum_iterations: int,
) -> QeElectronsCard:
    return QeElectronsCard(
        lines=(
            f"conv_thr = {tolerance_ry:.10e}",
            f"electron_maxstep = {maximum_iterations}",
        )
    )


def _build_relaxation_ions_card(
    options: QeIonicRelaxationOptions,
) -> QeIonsCard:
    return QeIonsCard(lines=(f"ion_dynamics = '{options.dynamics.value}'",))


def _build_lattice_vector_relaxation_card(
    options: QeLatticeVectorRelaxationOptions,
) -> QeCellCard:
    return QeCellCard(
        lines=(
            f"cell_dynamics = '{options.dynamics.value}'",
            f"press = {options.target_pressure_kbar:.10f}",
            f"press_conv_thr = {options.pressure_tolerance_kbar:.10f}",
            f"cell_dofree = '{options.degrees_of_freedom.value}'",
        )
    )


def _build_relaxation_atomic_species_card(
    configuration: QePwRelaxConfiguration,
) -> QeAtomicSpeciesCard:
    return QeAtomicSpeciesCard(
        lines=tuple(
            f"{item.symbol} {item.mass_amu:.10g} {item.pseudopotential_filename}"
            for item in configuration.species
        )
    )


def _build_relaxation_kpoints_card(
    specification: PwDftRelaxationSpecification,
) -> QeKpointsCard:
    return QeKpointsCard(
        option="automatic",
        lines=(
            " ".join(
                str(value)
                for value in (
                    *specification.kpoint_sampling.mesh,
                    *specification.kpoint_sampling.shift,
                )
            ),
        ),
    )


def _build_relaxation_cell_parameters_card(
    simulation: ResolvedPwDftSimulation,
    *,
    precision: int,
) -> QeCellParametersCard:
    unit_cell = simulation.unit_cell
    length_factor = ModelSystemUnitConverter.conversion_factor(
        unit_cell.H.unit,
        PhysicalUnit("angstrom"),
    )
    return QeCellParametersCard(
        option="(angstrom)",
        lines=tuple(
            _format_vector(unit_cell.H.magnitude[:, index] * length_factor, precision)
            for index in range(3)
        ),
    )


def _build_relaxation_atomic_positions_card(
    simulation: ResolvedPwDftSimulation,
    *,
    precision: int,
) -> QeAtomicPositionsCard:
    return QeAtomicPositionsCard(
        option="(crystal)",
        lines=tuple(
            f"{atom.symbol} "
            f"{_format_vector(atom.position_fractional.magnitude, precision)}"
            for atom in simulation.unit_cell.atomic_basis.atoms
        ),
    )


def _conversion_factor(source: str, target: str) -> float:
    return ModelSystemUnitConverter.conversion_factor(
        PhysicalUnit(source), PhysicalUnit(target)
    )


def _format_vector(values: NDArray[np.float64], precision: int) -> str:
    first, second, third = values
    return " ".join(f"{float(value):.{precision}f}" for value in (first, second, third))
