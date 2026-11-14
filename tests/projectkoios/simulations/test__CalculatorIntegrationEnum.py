from __future__ import annotations

import unittest

from projectkoios.simulations.calculator import CalculatorIntegrationEnum


class TestCalculatorIntegrationEnum(unittest.TestCase):
    def test_exposes_the_reviewed_integration_vocabulary(self) -> None:
        self.assertEqual(
            tuple(member.to_wire() for member in CalculatorIntegrationEnum),
            ("quantum-espresso", "vasp", "abinit"),
        )

    def test_round_trips_exact_wire_values(self) -> None:
        self.assertIs(
            CalculatorIntegrationEnum.from_wire("quantum-espresso"),
            CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        )
        self.assertIs(
            CalculatorIntegrationEnum.from_wire("vasp"),
            CalculatorIntegrationEnum.VASP,
        )
        self.assertIs(
            CalculatorIntegrationEnum.from_wire("abinit"),
            CalculatorIntegrationEnum.ABINIT,
        )

    def test_rejects_unreviewed_or_inexact_wire_values(self) -> None:
        for wire in ("qe", "Quantum ESPRESSO", "mock", " quantum-espresso "):
            with self.subTest(wire=wire), self.assertRaises(ValueError):
                CalculatorIntegrationEnum.from_wire(wire)


if __name__ == "__main__":
    unittest.main()
