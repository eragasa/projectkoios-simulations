from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pseudopotential import DftPwPseudopotential


class DftPwPseudopotentialTest(unittest.TestCase):
    def test_binds_parameterization_to_exact_artifact_identity(self) -> None:
        pseudopotential = _pseudopotential()

        self.assertEqual(pseudopotential.symbol, "Si")
        self.assertEqual(pseudopotential.exchange_correlation, "PBE")
        self.assertEqual(pseudopotential.filename, "Si.upf")
        self.assertIs(
            pseudopotential.calculator,
            CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        )
        self.assertEqual(
            DftPwPseudopotential.from_dict(pseudopotential.to_dict()),
            pseudopotential,
        )
        self.assertEqual(
            DftPwPseudopotential.from_json(pseudopotential.to_json()),
            pseudopotential,
        )

    def test_rejects_non_element_symbol(self) -> None:
        with self.assertRaisesRegex(ValueError, "must be an element symbol"):
            _pseudopotential(symbol="silicon")

    def test_rejects_path_as_filename(self) -> None:
        with self.assertRaisesRegex(ValueError, "must be a basename"):
            _pseudopotential(filename="pseudo/Si.upf")

    def test_verifies_an_exact_local_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "Si.upf"
            content = b"exact pseudopotential"
            path.write_bytes(content)
            pseudopotential = _pseudopotential(
                sha256=hashlib.sha256(content).hexdigest(),
                byte_size=len(content),
            )

            pseudopotential.verify_path(path)

    def test_rejects_mismatched_local_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "Si.upf"
            path.write_bytes(b"other pseudopotential")

            with self.assertRaisesRegex(ValueError, "byte size must match"):
                _pseudopotential().verify_path(path)


def _pseudopotential(
    *,
    symbol: str = "Si",
    filename: str = "Si.upf",
    sha256: str = "a" * 64,
    byte_size: int = 225602,
) -> DftPwPseudopotential:
    return DftPwPseudopotential(
        symbol=symbol,
        exchange_correlation="PBE",
        formalism="norm-conserving",
        relativistic_treatment="scalar-relativistic",
        valence_electrons=4,
        calculator=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        filename=filename,
        sha256=sha256,
        byte_size=byte_size,
    )


if __name__ == "__main__":
    unittest.main()
