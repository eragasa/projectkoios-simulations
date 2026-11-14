"""Construct the maintained Quantum ESPRESSO single-SCF example."""

from __future__ import annotations

from pathlib import Path

from projectkoios.integrations.quantumespresso.pw.scf.workflow.configuration import (
    QePwScfWorkflowConfiguration,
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

CONFIGURATION = QePwScfWorkflowConfiguration(
    simulation=SimulationRecordReference(
        simulation_id="Si.PrimitiveUnitCell.QE.SCF.Single",
        representation=SimulationRepresentation.PW_DFT_SCF,
        schema_version=1,
        byte_size=1841,
        sha256="87b9a0d3640e707d79aa1026cbbfd77f15dd1a91f3b7094b08b6987b650893a3",
    ),
    calculation=PwDftScfSingleCalculation(campaign_id="silicon-scf-qe"),
    runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
    replay=PwDftScfReplayConfiguration(
        registration=PwDftScfTaskRegistered(
            evaluation_id="silicon-qe-scf",
            task_id="retained-qe-task",
        ),
        completion=PwDftScfTaskCompleted(
            task_id="retained-qe-task",
            output_artifact_id="workspace/runs/si-scf-example/qe/pw.out",
        ),
    ),
    schema_version=1,
)


def main() -> None:
    """Write the canonical JSON representation beside this example."""
    Path(__file__).with_name("qe-single.json").write_bytes(CONFIGURATION.to_json())


if __name__ == "__main__":
    main()
