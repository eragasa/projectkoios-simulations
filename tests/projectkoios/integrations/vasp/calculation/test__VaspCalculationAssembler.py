from __future__ import annotations

import unittest

from projectkoios.integrations.vasp.calculation import (
    VaspCalculationAssembler,
    VaspCalculationAssembly,
    VaspCalculationEnum,
)
from projectkoios.simulations.dft.pw.settings import AlignmentKind


class VaspCalculationAssemblerTest(unittest.TestCase):
    def test_assembles_static_scf_controls(self) -> None:
        assembly = VaspCalculationAssembler(VaspCalculationEnum.SCF).assemble()

        self.assertEqual(_assignments(assembly), (("IBRION", "-1"), ("NSW", "0")))
        self.assertIs(assembly.alignment, AlignmentKind.conditional)
        self.assertTrue(assembly.is_complete)

    def test_assembles_nscf_without_concealing_required_chgcar(self) -> None:
        assembly = VaspCalculationAssembler(VaspCalculationEnum.NSCF).assemble()

        self.assertEqual(
            _assignments(assembly),
            (("IBRION", "-1"), ("NSW", "0"), ("ICHARG", "11")),
        )
        self.assertEqual(assembly.required_inputs, ("self-consistent CHGCAR",))
        self.assertFalse(assembly.is_complete)

    def test_assembles_bands_with_run_state_and_kpoint_requirements(self) -> None:
        assembly = VaspCalculationAssembler(VaspCalculationEnum.BANDS).assemble()

        self.assertEqual(
            assembly.required_inputs,
            ("self-consistent CHGCAR", "band-path KPOINTS"),
        )
        self.assertFalse(assembly.is_complete)

    def test_assembles_relaxation_without_inventing_step_budget(self) -> None:
        expected = {
            VaspCalculationEnum.RELAX: (("IBRION", "2"), ("ISIF", "2")),
            VaspCalculationEnum.VC_RELAX: (("IBRION", "2"), ("ISIF", "3")),
        }
        for calculation, assignments in expected.items():
            with self.subTest(calculation=calculation):
                assembly = VaspCalculationAssembler(calculation).assemble()
                self.assertEqual(_assignments(assembly), assignments)
                self.assertIs(assembly.alignment, AlignmentKind.approximate)
                self.assertEqual(assembly.required_inputs, ("INCAR.NSW",))

    def test_assembles_md_without_inventing_dynamics_policy(self) -> None:
        expected = {
            VaspCalculationEnum.MD: (("IBRION", "0"),),
            VaspCalculationEnum.VC_MD: (("IBRION", "0"), ("ISIF", "3")),
        }
        for calculation, assignments in expected.items():
            with self.subTest(calculation=calculation):
                assembly = VaspCalculationAssembler(calculation).assemble()
                self.assertEqual(_assignments(assembly), assignments)
                self.assertIs(assembly.alignment, AlignmentKind.conditional)
                self.assertIn("INCAR.NSW", assembly.required_inputs)
                self.assertIn("INCAR.POTIM", assembly.required_inputs)


def _assignments(
    assembly: VaspCalculationAssembly,
) -> tuple[tuple[str, str], ...]:
    return tuple(
        (assignment.tag, assignment.value)
        for assignment in assembly.input_file.assignments
    )


if __name__ == "__main__":
    unittest.main()
