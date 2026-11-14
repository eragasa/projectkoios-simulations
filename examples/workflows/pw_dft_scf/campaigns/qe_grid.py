"""Construct the maintained Quantum ESPRESSO convergence-grid example."""

from __future__ import annotations

from pathlib import Path

from projectkoios.integrations.quantumespresso.pw.scf.convergence.workflow import (
    QePwScfConvergenceWorkflow,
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

CONFIGURATION = QePwScfConvergenceWorkflow(
    simulation=SimulationRecordReference(
        simulation_id="Si.PrimitiveUnitCell.QE.SCF.ConvergenceBase",
        representation=SimulationRepresentation.PW_DFT_SCF,
        schema_version=1,
        byte_size=1838,
        sha256="31a17eda8928ba26a73aa4b80bb2179a8e1493f5d035048547303bb1236a182f",
    ),
    convergence=PwDftScfConvergenceGrid(
        campaign_id="silicon-cross-qe",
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
    Path(__file__).with_name("qe-grid.json").write_bytes(CONFIGURATION.to_json())


if __name__ == "__main__":
    main()
