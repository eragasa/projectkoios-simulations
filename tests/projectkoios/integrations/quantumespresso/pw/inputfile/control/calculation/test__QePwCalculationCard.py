from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError

from projectkoios.integrations.quantumespresso.pw.calculation import (
    QePwCalculationEnum,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.base import QeControlCard
from projectkoios.integrations.quantumespresso.pw.inputfile.control.calculation import (
    QePwCalculationCard,
)


class QePwCalculationCardTest(unittest.TestCase):
    def test_defaults_to_scf(self) -> None:
        card = QePwCalculationCard()

        self.assertIsInstance(card, QeControlCard)
        self.assertIs(card.calculation, QePwCalculationEnum.SCF)
        self.assertEqual(card.lines, ("calculation = 'scf'",))
        self.assertEqual(card.tag, "&CONTROL")

    def test_renders_every_documented_calculation_value(self) -> None:
        expected = {
            QePwCalculationEnum.SCF: "scf",
            QePwCalculationEnum.NSCF: "nscf",
            QePwCalculationEnum.BANDS: "bands",
            QePwCalculationEnum.RELAX: "relax",
            QePwCalculationEnum.MD: "md",
            QePwCalculationEnum.VC_RELAX: "vc-relax",
            QePwCalculationEnum.VC_MD: "vc-md",
        }
        for calculation, rendered in expected.items():
            with self.subTest(calculation=calculation):
                card = QePwCalculationCard(calculation)
                self.assertEqual(card.lines, (f"calculation = '{rendered}'",))

    def test_rejects_untyped_values(self) -> None:
        with self.assertRaisesRegex(TypeError, "QePwCalculationEnum"):
            QePwCalculationCard("scf")  # type: ignore[arg-type]

    def test_is_immutable_and_slotted(self) -> None:
        card = QePwCalculationCard()

        self.assertFalse(hasattr(card, "__dict__"))
        with self.assertRaises(FrozenInstanceError):
            card.calculation = QePwCalculationEnum.NSCF  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
