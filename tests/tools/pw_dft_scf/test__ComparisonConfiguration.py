from __future__ import annotations

import unittest
from pathlib import Path

from projectkoios.simulations.workflows.pw_dft_scf.comparison import (
    PwDftScfEnergyAlignmentKind,
)
from projectkoios.simulations.workflows.pw_dft_scf.convergence.comparison import (
    PwDftScfConvergenceTestKind,
)
from tools.pw_dft_scf.comparison_configuration import (
    PwDftScfConvergenceComparisonConfiguration,
    PwDftScfSingleComparisonConfiguration,
)

_REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
_COMPARISON_ROOT = _REPOSITORY_ROOT / "examples/workflows/pw_dft_scf/comparisons"


class TestComparisonConfiguration(unittest.TestCase):
    def test_single_configuration_has_exact_canonical_json_round_trip(self) -> None:
        path = _COMPARISON_ROOT / "single-qe-vs-vasp.json"

        configuration = PwDftScfSingleComparisonConfiguration.from_json(
            path.read_bytes()
        )

        self.assertEqual(configuration.to_json(), path.read_bytes())
        self.assertEqual(configuration.schema_version, 1)
        self.assertEqual(
            configuration.left_alignment.kind,
            PwDftScfEnergyAlignmentKind.EXPLICIT_REFERENCE,
        )
        self.assertEqual(
            configuration.right_alignment.kind,
            PwDftScfEnergyAlignmentKind.NATIVE,
        )

    def test_convergence_configurations_have_exact_typed_json_round_trip(self) -> None:
        expected = {
            "cutoff-qe-vs-vasp.json": (PwDftScfConvergenceTestKind.WAVEFUNCTION_CUTOFF),
            "grid-qe-vs-vasp.json": PwDftScfConvergenceTestKind.CROSS,
            "kpoint-qe-vs-vasp.json": PwDftScfConvergenceTestKind.K_POINTS,
        }

        for filename, kind in expected.items():
            with self.subTest(filename=filename):
                path = _COMPARISON_ROOT / filename
                configuration = PwDftScfConvergenceComparisonConfiguration.from_json(
                    path.read_bytes()
                )
                self.assertEqual(configuration.to_json(), path.read_bytes())
                self.assertEqual(configuration.kind, kind)
                self.assertEqual(configuration.schema_version, 1)

    def test_comparison_campaign_references_must_be_relative(self) -> None:
        path = _COMPARISON_ROOT / "kpoint-qe-vs-vasp.json"
        configuration = PwDftScfConvergenceComparisonConfiguration.from_json(
            path.read_bytes()
        )

        with self.assertRaises(ValueError):
            PwDftScfConvergenceComparisonConfiguration(
                comparison_id=configuration.comparison_id,
                input_alignment_id=configuration.input_alignment_id,
                kind=configuration.kind,
                left_campaign="/tmp/qe-kpoint.json",
                right_campaign=configuration.right_campaign,
                schema_version=1,
            )
