from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pytest

from projectkoios.integrations.quantumespresso.pw.configuration import (
    QePwConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.base import (
    QeAtomicSpecies,
)
from projectkoios.integrations.quantumespresso.pw.scf import (
    integration as qe_integration,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pw.scf.integration import (
    PwDftScfIntegrationRegistry,
)

pytestmark = pytest.mark.integration


class QePwDftScfIntegrationTest(unittest.TestCase):
    def test_qe_resolves_by_its_stable_id(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            artifact_root = Path(temporary_directory)
            qe = qe_integration.QePwDftScfIntegration(
                artifact_root=artifact_root,
                configuration=QePwConfiguration(
                    species=(
                        QeAtomicSpecies(
                            symbol="Si",
                            mass_amu=28.086,
                            pseudopotential_filename="Si.upf",
                        ),
                    ),
                    charge_density_cutoff_ratio=8.0,
                    electronic_tolerance_ry=1.0e-6,
                    electronic_atol_ry=1.0e-15,
                    magnetic_moment_atol_mu_b=1.0e-12,
                    prefix="system",
                    pseudo_dir="./",
                    outdir="./tmp/",
                    input_filename="pw.in",
                    coordinate_precision=8,
                ),
            )
            registry = PwDftScfIntegrationRegistry(integrations=(qe,))

            resolved_qe = registry.resolve(CalculatorIntegrationEnum.QUANTUM_ESPRESSO)

        self.assertIs(resolved_qe, qe)


if __name__ == "__main__":
    unittest.main()
