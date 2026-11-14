from __future__ import annotations

import unittest
from dataclasses import replace

from projectkoios.integrations.quantumespresso.pw.inputfile import QePwInputAssembler
from projectkoios.integrations.quantumespresso.pw.inputfile.base import (
    QeAtomicSpecies,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.cell import (
    QeCellDegreesOfFreedom,
    QeCellDynamics,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.ions import QeIonDynamics
from projectkoios.integrations.quantumespresso.pw.inputfile.model import (
    PwInputWriter,
    QePwInputFile,
)
from projectkoios.integrations.quantumespresso.pw.relax.assembly import (
    QePwRelaxInputAssembler,
)
from projectkoios.integrations.quantumespresso.pw.relax.configuration import (
    QePwRelaxConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.relax.integration import (
    QePwRelaxIntegration,
)
from projectkoios.integrations.quantumespresso.pw.vc_relax.configuration import (
    QePwVcRelaxConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.vc_relax.integration import (  # noqa: E501
    QePwVcRelaxIntegration,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import CalculatorInputRecord
from projectkoios.simulations.dft.electronic import (
    DftChargeState,
    DftSpinMode,
    DftSpinTreatment,
)
from projectkoios.simulations.dft.pseudopotential import (
    DftPwPseudopotential,
)
from projectkoios.simulations.dft.pw.relaxation.base import PwDftRelaxationScope
from projectkoios.simulations.dft.pw.relaxation.integration import (
    PwDftRelaxationInputPreparer,
    PwDftRelaxationIntegrationRegistry,
)
from tests.projectkoios.simulations.dft.pw.relaxation.support import (
    silicon_relaxation_request,
)
from tests.projectkoios.simulations.dft.pw.support import silicon_structure_resolution


class QePwRelaxInputAssemblerTest(unittest.TestCase):
    def test_inherits_public_pw_input_assembler(self) -> None:
        self.assertTrue(issubclass(QePwRelaxInputAssembler, QePwInputAssembler))

    def test_renders_fixed_cell_input_from_shared_components(self) -> None:
        request = silicon_relaxation_request(PwDftRelaxationScope.ATOMIC_POSITIONS)
        input_file = QePwRelaxInputAssembler(
            specification=request.specification,
            structure=silicon_structure_resolution(),
            configuration=_configuration(),
        ).assemble()

        self.assertEqual(type(input_file), QePwInputFile)
        text = _text(input_file)
        self.assertIn("calculation = 'relax'", text)
        self.assertNotIn("&CELL", text)
        self.assertIn("K_POINTS automatic\n 4 4 4 0 0 0", text)
        self.assertIn("occupations = 'fixed'", text)
        self.assertIn("electron_maxstep = 100", text)
        self.assertIn("tstress = .true.", text)

    def test_translates_disabled_spatial_and_time_reversal_symmetry(self) -> None:
        request = silicon_relaxation_request(PwDftRelaxationScope.ATOMIC_POSITIONS)
        request = replace(
            request,
            specification=replace(
                request.specification,
                kpoint_sampling=replace(
                    request.specification.kpoint_sampling,
                    use_spatial_symmetry=False,
                    use_time_reversal=False,
                ),
            ),
        )

        text = _text(
            QePwRelaxInputAssembler(
                specification=request.specification,
                structure=silicon_structure_resolution(),
                configuration=_configuration(),
            ).assemble()
        )

        self.assertIn("nosym = .true.", text)
        self.assertIn("noinv = .true.", text)

    def test_translates_charge_and_constrained_collinear_spin(self) -> None:
        request = silicon_relaxation_request(PwDftRelaxationScope.ATOMIC_POSITIONS)
        request = replace(
            request,
            specification=replace(
                request.specification,
                simulation=replace(
                    request.specification.simulation,
                    charge=DftChargeState(delta_n_electrons=1, charge_state=-1),
                    spin=DftSpinTreatment(
                        mode=DftSpinMode.COLLINEAR,
                        spin_channel_electron_difference=1,
                        constrain_spin_channel_difference=True,
                    ),
                    pseudopotentials=(
                        DftPwPseudopotential(
                            symbol="Si",
                            exchange_correlation="PBE",
                            formalism="ultrasoft",
                            relativistic_treatment="scalar-relativistic",
                            valence_electrons=4,
                            calculator=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
                            filename="Si.test.UPF",
                            sha256="1" * 64,
                            byte_size=100,
                        ),
                    ),
                ),
            ),
        )

        text = _text(
            QePwRelaxInputAssembler(
                specification=request.specification,
                structure=silicon_structure_resolution(),
                configuration=_configuration(),
            ).assemble()
        )
        self.assertIn("tot_charge = -1", text)
        self.assertIn("nspin = 2", text)
        self.assertIn("tot_magnetization = 1", text)

    def test_rejects_unsupported_spin_orbit_treatment(self) -> None:
        request = silicon_relaxation_request(PwDftRelaxationScope.ATOMIC_POSITIONS)
        request = replace(
            request,
            specification=replace(
                request.specification,
                simulation=replace(
                    request.specification.simulation,
                    spin=DftSpinTreatment(
                        mode=DftSpinMode.SPIN_ORBIT,
                        spin_quantization_axis=(0.0, 0.0, 1.0),
                    ),
                ),
            ),
        )
        with self.assertRaisesRegex(NotImplementedError, "only unpolarized"):
            QePwRelaxInputAssembler(
                specification=request.specification,
                structure=silicon_structure_resolution(),
                configuration=_configuration(),
            ).assemble()

    def test_input_preparer_selects_fixed_cell_integration(self) -> None:
        integration = QePwRelaxIntegration(_configuration())
        preparer = PwDftRelaxationInputPreparer(
            registry=PwDftRelaxationIntegrationRegistry(integrations=(integration,))
        )
        prepared_input = preparer.prepare(
            integration_id=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
            request=silicon_relaxation_request(PwDftRelaxationScope.ATOMIC_POSITIONS),
            structure=silicon_structure_resolution(),
        )
        self.assertIs(
            prepared_input.integration_id,
            CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        )

    def test_input_preparer_selects_mode_by_scope(self) -> None:
        preparer = PwDftRelaxationInputPreparer(
            registry=PwDftRelaxationIntegrationRegistry(
                integrations=(
                    QePwRelaxIntegration(_configuration()),
                    QePwVcRelaxIntegration(_vc_configuration()),
                )
            )
        )
        fixed = preparer.prepare(
            integration_id=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
            request=silicon_relaxation_request(PwDftRelaxationScope.ATOMIC_POSITIONS),
            structure=silicon_structure_resolution(),
        )
        variable = preparer.prepare(
            integration_id=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
            request=silicon_relaxation_request(
                PwDftRelaxationScope.ATOMIC_POSITIONS_AND_CELL
            ),
            structure=silicon_structure_resolution(),
        )
        self.assertIn("calculation = 'relax'", _text(fixed))
        self.assertIn("calculation = 'vc-relax'", _text(variable))

    def test_rejects_variable_cell_scope(self) -> None:
        with self.assertRaisesRegex(ValueError, "atomic-positions-only"):
            request = silicon_relaxation_request(
                PwDftRelaxationScope.ATOMIC_POSITIONS_AND_CELL
            )
            QePwRelaxInputAssembler(
                specification=request.specification,
                structure=silicon_structure_resolution(),
                configuration=_configuration(),
            ).assemble()


def _text(value: QePwInputFile | CalculatorInputRecord) -> str:
    if type(value) is QePwInputFile:
        return PwInputWriter().render(value)
    return value.artifacts[0].content.decode("ascii")


def _configuration() -> QePwRelaxConfiguration:
    return QePwRelaxConfiguration(
        species=(QeAtomicSpecies("Si", 28.086, "Si.test.UPF"),),
        ion_dynamics=QeIonDynamics.BFGS,
        charge_density_cutoff_ratio=8.0,
        electronic_tolerance_ry=1.0e-8,
        electronic_atol_ry=1.0e-15,
        magnetic_moment_atol_mu_b=1.0e-12,
        prefix="system",
        pseudo_dir="./",
        outdir="./tmp/",
        input_filename="pw.in",
        coordinate_precision=8,
    )


def _vc_configuration() -> QePwVcRelaxConfiguration:
    return QePwVcRelaxConfiguration(
        species=(QeAtomicSpecies("Si", 28.086, "Si.test.UPF"),),
        ion_dynamics=QeIonDynamics.BFGS,
        charge_density_cutoff_ratio=8.0,
        electronic_tolerance_ry=1.0e-8,
        electronic_atol_ry=1.0e-15,
        magnetic_moment_atol_mu_b=1.0e-12,
        prefix="system",
        pseudo_dir="./",
        outdir="./tmp/",
        input_filename="pw.in",
        coordinate_precision=8,
        cell_dynamics=QeCellDynamics.BFGS,
        cell_degrees_of_freedom=QeCellDegreesOfFreedom.ALL,
    )


if __name__ == "__main__":
    unittest.main()
