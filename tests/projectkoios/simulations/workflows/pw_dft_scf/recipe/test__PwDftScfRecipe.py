from __future__ import annotations

import unittest

from projectkoios.simulations.workflows.pw_dft_scf.convergence.policy import (
    PwDftScfConvergencePolicy,
)
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfCampaignEnum,
    PwDftScfCampaignKind,
    PwDftScfConvergenceGrid,
    PwDftScfEncutConvergence,
    PwDftScfEncutConvergenceRecipe,
    PwDftScfGridConvergenceRecipe,
    PwDftScfKpointConvergence,
    PwDftScfKpointConvergenceRecipe,
    PwDftScfSingleCalculation,
    PwDftScfSingleCalculationRecipe,
)
from tests.projectkoios.simulations.workflows.support import silicon_scf_request


class PwDftScfRecipeTest(unittest.TestCase):
    def test_supports_all_four_scientific_workflow_modes(self) -> None:
        base = silicon_scf_request()
        policy = PwDftScfConvergencePolicy(cutoff_increment_ev=50.0)
        single = PwDftScfSingleCalculationRecipe("si-single", base)
        kpoint = PwDftScfKpointConvergenceRecipe("si-kpoint", base, (4, 6, 8), policy)
        encut = PwDftScfEncutConvergenceRecipe(
            "si-encut", base, (300.0, 350.0, 400.0), policy
        )
        grid = PwDftScfGridConvergenceRecipe(
            "si-grid",
            base,
            (4, 6, 8),
            (300.0, 350.0, 400.0),
            policy,
        )

        self.assertEqual(single.base_request, base)
        self.assertEqual(len(kpoint.coordinates()), 3)
        self.assertEqual(len(encut.coordinates()), 3)
        self.assertEqual(len(grid.coordinates()), 9)
        request = grid.request_for(grid.coordinates()[0], scope="initial")
        self.assertEqual(request.specification.kpoint_sampling.mesh, (4, 4, 4))
        self.assertEqual(request.specification.wavefunction_cutoff_ev, 300.0)
        self.assertNotEqual(
            request.specification.simulation_id,
            base.specification.simulation_id,
        )

    def test_campaign_id_requires_only_a_nonempty_built_in_string(self) -> None:
        declaration = PwDftScfSingleCalculation(campaign_id="Silicon SCF / QE")

        self.assertEqual(declaration.campaign_id, "Silicon SCF / QE")
        with self.assertRaises(ValueError):
            PwDftScfSingleCalculation(campaign_id="")
        with self.assertRaises(TypeError):
            PwDftScfSingleCalculation(campaign_id=True)  # type: ignore[arg-type]

    def test_campaign_kind_maps_each_wire_enum_to_one_concrete_class(self) -> None:
        self.assertIs(
            PwDftScfCampaignKind[PwDftScfCampaignEnum.SINGLE],
            PwDftScfSingleCalculation,
        )
        self.assertIs(
            PwDftScfCampaignKind[PwDftScfCampaignEnum.KPOINT],
            PwDftScfKpointConvergence,
        )
        self.assertIs(
            PwDftScfCampaignKind[PwDftScfCampaignEnum.ENCUT],
            PwDftScfEncutConvergence,
        )
        self.assertIs(
            PwDftScfCampaignKind[PwDftScfCampaignEnum.GRID],
            PwDftScfConvergenceGrid,
        )


if __name__ == "__main__":
    unittest.main()
