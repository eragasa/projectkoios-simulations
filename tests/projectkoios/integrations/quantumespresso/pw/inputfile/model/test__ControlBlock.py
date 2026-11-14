from __future__ import annotations

import dataclasses
import math
import unittest

from projectkoios.integrations.quantumespresso.pw.calculation import (
    QePwCalculationEnum,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.model import (
    ControlBlock,
)


class ControlBlockTest(unittest.TestCase):
    def test_retains_typed_calculation(self) -> None:
        block = ControlBlock(calculation=QePwCalculationEnum.SCF)

        self.assertIs(block.calculation, QePwCalculationEnum.SCF)

    def test_renders_typed_relaxation_controls(self) -> None:
        block = ControlBlock(
            calculation=QePwCalculationEnum.RELAX,
            maximum_steps=50,
            total_energy_tolerance_ry=1.0e-5,
            force_tolerance_ry_per_bohr=2.0e-4,
            print_forces=True,
            print_stress=False,
        )

        self.assertEqual(
            block.to_input_group().lines,
            (
                "calculation = 'relax'",
                "nstep = 50",
                "etot_conv_thr = 1.0000000000e-05",
                "forc_conv_thr = 2.0000000000e-04",
                "tprnfor = .true.",
                "tstress = .false.",
            ),
        )

    def test_rejects_nonfinite_relaxation_tolerance(self) -> None:
        with self.assertRaisesRegex(ValueError, "positive finite float"):
            ControlBlock(
                calculation=QePwCalculationEnum.RELAX,
                total_energy_tolerance_ry=math.inf,
            )

    def test_is_immutable(self) -> None:
        block = ControlBlock(calculation=QePwCalculationEnum.BANDS)

        with self.assertRaises(dataclasses.FrozenInstanceError):
            block.calculation = QePwCalculationEnum.SCF  # type: ignore[misc]

    def test_rejects_an_untyped_string(self) -> None:
        with self.assertRaisesRegex(TypeError, "must be a QePwCalculationEnum"):
            ControlBlock(calculation="scf")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
