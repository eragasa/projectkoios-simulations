from __future__ import annotations

import unittest

from projectkoios.integrations.quantumespresso.pw.inputfile import QePwInputAssembler
from projectkoios.integrations.quantumespresso.pw.inputfile.base import (
    QeAtomicSpecies,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.cell import (
    QeCellDegreesOfFreedom,
    QeCellDynamics,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.ions import (
    QeIonDynamics,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.model import (
    PwInputWriter,
    QePwInputFile,
)
from projectkoios.integrations.quantumespresso.pw.vc_relax.assembly import (
    QePwVcRelaxInputAssembler,
)
from projectkoios.integrations.quantumespresso.pw.vc_relax.configuration import (
    QePwVcRelaxConfiguration,
)
from projectkoios.simulations.dft.pw.relaxation.base import (
    PwDftRelaxationScope,
)
from tests.projectkoios.simulations.dft.pw.relaxation.support import (
    silicon_relaxation_request,
)
from tests.projectkoios.simulations.dft.pw.support import silicon_structure_resolution


class QePwVcRelaxInputAssemblerTest(unittest.TestCase):
    def test_inherits_public_pw_input_assembler(self) -> None:
        self.assertTrue(issubclass(QePwVcRelaxInputAssembler, QePwInputAssembler))

    def test_renders_variable_cell_input_from_shared_components(self) -> None:
        input_file = _assemble(_configuration())

        self.assertEqual(type(input_file), QePwInputFile)
        text = _text(input_file)
        self.assertIn("calculation = 'vc-relax'", text)
        self.assertIn("tstress = .true.", text)
        self.assertIn("&CELL", text)
        self.assertIn("cell_dynamics = 'bfgs'", text)
        self.assertIn("cell_dofree = 'all'", text)
        self.assertIn("press = 0.0000000000", text)
        self.assertIn("press_conv_thr = 0.5000000000", text)

    def test_accepts_both_maintained_damped_optimizer_pairs(self) -> None:
        for cell_dynamics in (
            QeCellDynamics.DAMPED_PARRINELLO_RAHMAN,
            QeCellDynamics.DAMPED_WENTZCOVITCH,
        ):
            with self.subTest(cell_dynamics=cell_dynamics.value):
                prepared_input = _assemble(
                    _configuration(
                        ion_dynamics=QeIonDynamics.DAMP,
                        cell_dynamics=cell_dynamics,
                    )
                )

                self.assertIn(
                    f"cell_dynamics = '{cell_dynamics.value}'",
                    _text(prepared_input),
                )
                self.assertIn(
                    "ion_dynamics = 'damp'",
                    _text(prepared_input),
                )

    def test_rejects_fire_for_variable_cell_relaxation(self) -> None:
        configuration = _configuration(ion_dynamics=QeIonDynamics.FIRE)

        with self.assertRaisesRegex(ValueError, "invalid for vc-relax"):
            _assemble(configuration)

    def test_rejects_incompatible_ion_and_cell_algorithms(self) -> None:
        configuration = _configuration(
            ion_dynamics=QeIonDynamics.DAMP,
            cell_dynamics=QeCellDynamics.BFGS,
        )

        with self.assertRaisesRegex(ValueError, "incompatible"):
            _assemble(configuration)

    def test_rejects_documented_but_unimplemented_cell_algorithm(self) -> None:
        configuration = _configuration(cell_dynamics=QeCellDynamics.STEEPEST_DESCENT)

        with self.assertRaisesRegex(NotImplementedError, "not implemented"):
            _assemble(configuration)


def _assemble(configuration: QePwVcRelaxConfiguration) -> QePwInputFile:
    request = silicon_relaxation_request(PwDftRelaxationScope.ATOMIC_POSITIONS_AND_CELL)
    return QePwVcRelaxInputAssembler(
        specification=request.specification,
        structure=silicon_structure_resolution(),
        configuration=configuration,
    ).assemble()


def _text(input_file: QePwInputFile) -> str:
    return PwInputWriter().render(input_file)


def _configuration(
    *,
    ion_dynamics: QeIonDynamics = QeIonDynamics.BFGS,
    cell_dynamics: QeCellDynamics = QeCellDynamics.BFGS,
) -> QePwVcRelaxConfiguration:
    return QePwVcRelaxConfiguration(
        species=(QeAtomicSpecies("Si", 28.086, "Si.test.UPF"),),
        ion_dynamics=ion_dynamics,
        charge_density_cutoff_ratio=8.0,
        electronic_tolerance_ry=1.0e-8,
        electronic_atol_ry=1.0e-15,
        magnetic_moment_atol_mu_b=1.0e-12,
        prefix="system",
        pseudo_dir="./",
        outdir="./tmp/",
        input_filename="pw.in",
        coordinate_precision=8,
        cell_dynamics=cell_dynamics,
        cell_degrees_of_freedom=QeCellDegreesOfFreedom.ALL,
    )
