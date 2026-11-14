from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from projectkoios.integrations.quantumespresso.pseudopotential import (
    QePwPseudopotential,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pseudopotential import DftPwPseudopotential


class QePwPseudopotentialTest(unittest.TestCase):
    def test_binds_a_verified_local_upf(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "Si.upf"
            content = b"exact UPF bytes"
            path.write_bytes(content)

            pseudopotential = _pseudopotential(content).at_path(path)

            self.assertIsInstance(pseudopotential, DftPwPseudopotential)
            self.assertEqual(pseudopotential.path, path)
            self.assertIs(
                pseudopotential.calculator,
                CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
            )

    def test_binds_a_symlink_to_verified_local_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            content = b"exact UPF bytes"
            target = root / "artifacts" / "canonical.upf"
            target.parent.mkdir()
            target.write_bytes(content)
            alias = root / "Si.upf"
            alias.symlink_to(target)

            pseudopotential = _pseudopotential(content).at_path(alias)

            self.assertEqual(pseudopotential.path, alias)

    def test_rejects_a_non_qe_calculator(self) -> None:
        with self.assertRaisesRegex(ValueError, "must target Quantum ESPRESSO"):
            QePwPseudopotential(
                symbol="Si",
                exchange_correlation="PBE",
                formalism="ONCVPSP",
                relativistic_treatment="scalar-relativistic",
                valence_electrons=4,
                calculator=CalculatorIntegrationEnum.VASP,
                filename="Si.upf",
                sha256="a" * 64,
                byte_size=225602,
            )

    def test_portable_serialization_omits_local_deployment(self) -> None:
        pseudopotential = _pseudopotential(b"exact UPF bytes")

        restored = QePwPseudopotential.from_json(pseudopotential.to_json())

        self.assertEqual(restored, pseudopotential)
        self.assertIsNone(restored.path)


def _pseudopotential(content: bytes) -> QePwPseudopotential:
    return QePwPseudopotential(
        symbol="Si",
        exchange_correlation="PBE",
        formalism="ONCVPSP",
        relativistic_treatment="scalar-relativistic",
        valence_electrons=4,
        calculator=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        filename="Si.upf",
        sha256=hashlib.sha256(content).hexdigest(),
        byte_size=len(content),
    )


if __name__ == "__main__":
    unittest.main()
