"""Construct the maintained VASP single-SCF example."""

from __future__ import annotations

from pathlib import Path

from projectkoios.integrations.vasp.pw_dft_scf.workflow.configuration import (
    VaspPwScfWorkflowConfiguration,
)
from projectkoios.simulations.dft.pw.scf.events import (
    PwDftScfTaskCompleted,
    PwDftScfTaskRegistered,
)
from projectkoios.simulations.library.record import (
    SimulationRecordReference,
    SimulationRepresentation,
)
from projectkoios.simulations.workflows.pw_dft_scf.configuration import (
    PwDftScfReplayConfiguration,
    PwDftScfRuntimeConfiguration,
)
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfSingleCalculation,
)

CONFIGURATION = VaspPwScfWorkflowConfiguration(
    simulation=SimulationRecordReference(
        simulation_id="Si.PrimitiveUnitCell.VASP.SCF.Single",
        representation=SimulationRepresentation.PW_DFT_SCF,
        schema_version=1,
        byte_size=1782,
        sha256="d1946c081ac513a4f8deaa920dde8ff3ddbd1583cec4ea1c8b61f796a1443c7f",
    ),
    calculation=PwDftScfSingleCalculation(campaign_id="silicon-scf-vasp"),
    runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
    replay=PwDftScfReplayConfiguration(
        registration=PwDftScfTaskRegistered(
            evaluation_id="silicon-vasp-scf",
            task_id="retained-vasp-task",
        ),
        completion=PwDftScfTaskCompleted(
            task_id="retained-vasp-task",
            output_artifact_id="workspace/runs/si-scf-example/vasp/OUTCAR",
        ),
    ),
    schema_version=1,
)


def main() -> None:
    """Write the canonical JSON representation beside this example."""
    Path(__file__).with_name("vasp-single.json").write_bytes(CONFIGURATION.to_json())


if __name__ == "__main__":
    main()
