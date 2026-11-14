"""Construct the maintained VASP convergence-grid example."""

from __future__ import annotations

from pathlib import Path

from projectkoios.integrations.vasp.pw_dft_scf.convergence.workflow import (
    VaspPwScfConvergenceWorkflow,
)
from projectkoios.simulations.library.record import (
    SimulationRecordReference,
    SimulationRepresentation,
)
from projectkoios.simulations.workflows.pw_dft_scf.configuration import (
    PwDftScfRuntimeConfiguration,
)
from projectkoios.simulations.workflows.pw_dft_scf.convergence.policy import (
    PwDftScfConvergencePolicy,
)
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfConvergenceGrid,
)

CONFIGURATION = VaspPwScfConvergenceWorkflow(
    simulation=SimulationRecordReference(
        simulation_id="Si.PrimitiveUnitCell.VASP.SCF.Single",
        representation=SimulationRepresentation.PW_DFT_SCF,
        schema_version=1,
        byte_size=1782,
        sha256="d1946c081ac513a4f8deaa920dde8ff3ddbd1583cec4ea1c8b61f796a1443c7f",
    ),
    convergence=PwDftScfConvergenceGrid(
        campaign_id="silicon-cross-vasp",
        mesh_densities=(4, 6, 8),
        wavefunction_cutoffs_ev=(300.0, 350.0, 400.0),
        policy=PwDftScfConvergencePolicy(
            tolerance_mev_per_atom=1.0,
            required_consecutive_deltas=2,
            mesh_increment=2,
            cutoff_increment_ev=50.0,
            extension_steps=2,
            maximum_mesh_density=20,
            maximum_cutoff_ev=1200.0,
            maximum_grid_points=80,
        ),
    ),
    runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
    schema_version=1,
)


def main() -> None:
    """Write the canonical JSON representation beside this example."""
    Path(__file__).with_name("vasp-grid.json").write_bytes(CONFIGURATION.to_json())


if __name__ == "__main__":
    main()
