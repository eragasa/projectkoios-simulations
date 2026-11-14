from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from projectkoios.integrations.vasp.pseudopotential import VaspPwPseudopotential
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pseudopotential import DftPwPseudopotential


class TestVaspPwPseudopotential(unittest.TestCase):
    def test_binds_a_verified_local_potcar_component(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "Si.POTCAR"
            content = b"exact POTCAR component bytes"
            path.write_bytes(content)

            pseudopotential = _pseudopotential(content).at_path(path)

            self.assertIsInstance(pseudopotential, DftPwPseudopotential)
            self.assertEqual(pseudopotential.path, path)
            self.assertIs(
                pseudopotential.calculator,
                CalculatorIntegrationEnum.VASP,
            )

    def test_rejects_a_non_vasp_calculator(self) -> None:
        with self.assertRaisesRegex(ValueError, "must target VASP"):
            VaspPwPseudopotential(
                symbol="Si",
                exchange_correlation="PBE",
                formalism="PAW",
                relativistic_treatment="scalar-relativistic",
                valence_electrons=4,
                calculator=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
                filename="Si.POTCAR",
                sha256="a" * 64,
                byte_size=225602,
            )

    def test_portable_serialization_omits_local_deployment(self) -> None:
        pseudopotential = _pseudopotential(b"exact POTCAR component bytes")

        restored = VaspPwPseudopotential.from_json(pseudopotential.to_json())

        self.assertEqual(restored, pseudopotential)
        self.assertIsNone(restored.path)


def _pseudopotential(content: bytes) -> VaspPwPseudopotential:
    return VaspPwPseudopotential(
        symbol="Si",
        exchange_correlation="PBE",
        formalism="PAW",
        relativistic_treatment="scalar-relativistic",
        valence_electrons=4,
        calculator=CalculatorIntegrationEnum.VASP,
        filename="Si.POTCAR",
        sha256=hashlib.sha256(content).hexdigest(),
        byte_size=len(content),
    )


if __name__ == "__main__":
    unittest.main()
