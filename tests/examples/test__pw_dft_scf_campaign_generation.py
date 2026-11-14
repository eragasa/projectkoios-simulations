from __future__ import annotations

from pathlib import Path

from examples.workflows.pw_dft_scf.campaigns import (
    qe_cutoff,
    qe_grid,
    qe_kpoint,
    qe_single,
    vasp_cutoff,
    vasp_grid,
    vasp_kpoint,
    vasp_single,
)


class TestPwDftScfCampaignGeneration:
    def test_checked_in_json_is_the_exact_final_serialization(self) -> None:
        campaign_directory = (
            Path(__file__).resolve().parents[2]
            / "examples/workflows/pw_dft_scf/campaigns"
        )
        examples = (
            ("qe-single.json", qe_single.CONFIGURATION),
            ("qe-kpoint.json", qe_kpoint.CONFIGURATION),
            ("qe-cutoff.json", qe_cutoff.CONFIGURATION),
            ("qe-grid.json", qe_grid.CONFIGURATION),
            ("vasp-single.json", vasp_single.CONFIGURATION),
            ("vasp-kpoint.json", vasp_kpoint.CONFIGURATION),
            ("vasp-cutoff.json", vasp_cutoff.CONFIGURATION),
            ("vasp-grid.json", vasp_grid.CONFIGURATION),
        )

        for filename, configuration in examples:
            assert (campaign_directory / filename).read_bytes() == (
                configuration.to_json()
            )
