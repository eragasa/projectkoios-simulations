from __future__ import annotations

import unittest

from projectkoios.simulations.dft import DftXcFunctionalEnum
from projectkoios.simulations.dft.pseudopotential import RelativisticTreatmentEnum


class TestDftVocabulary(unittest.TestCase):
    def test_exposes_only_the_demonstrated_xc_functional(self) -> None:
        self.assertEqual(
            tuple(member.to_wire() for member in DftXcFunctionalEnum),
            ("pbe",),
        )

    def test_exposes_scalar_and_full_relativistic_treatments(self) -> None:
        self.assertEqual(
            tuple(member.to_wire() for member in RelativisticTreatmentEnum),
            ("scalar-relativistic", "fully-relativistic"),
        )

    def test_round_trips_exact_wire_values(self) -> None:
        self.assertIs(DftXcFunctionalEnum.from_wire("pbe"), DftXcFunctionalEnum.PBE)
        self.assertIs(
            RelativisticTreatmentEnum.from_wire("fully-relativistic"),
            RelativisticTreatmentEnum.FULL,
        )


if __name__ == "__main__":
    unittest.main()
