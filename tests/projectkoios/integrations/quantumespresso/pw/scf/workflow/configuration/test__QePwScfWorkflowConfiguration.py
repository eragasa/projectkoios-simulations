from __future__ import annotations

from projectkoios.integrations.quantumespresso.pw.scf.workflow.configuration import (
    QePwScfWorkflowConfiguration,
)
from projectkoios.simulations.library.record import (
    SimulationRecordReference,
    SimulationRepresentation,
)
from projectkoios.simulations.workflows.pw_dft_scf.configuration import (
    PwDftScfRuntimeConfiguration,
    PwDftScfWorkflowConfiguration,
)
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfSingleCalculation,
)


class TestQePwScfWorkflowConfiguration:
    def test_round_trips_provider_owned_workflow_identity(self) -> None:
        configuration = QePwScfWorkflowConfiguration(
            simulation=SimulationRecordReference(
                simulation_id="Si.PrimitiveUnitCell.QE.SCF.Single",
                representation=SimulationRepresentation.PW_DFT_SCF,
                schema_version=1,
                byte_size=1,
                sha256="a" * 64,
            ),
            calculation=PwDftScfSingleCalculation(campaign_id="silicon-scf-qe"),
            runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
            replay=None,
            schema_version=1,
        )

        assert issubclass(
            QePwScfWorkflowConfiguration,
            PwDftScfWorkflowConfiguration,
        )
        assert QePwScfWorkflowConfiguration.__module__.startswith(
            "projectkoios.integrations.quantumespresso"
        )
        assert (
            QePwScfWorkflowConfiguration.from_json(configuration.to_json())
            == configuration
        )
        assert configuration.to_dict()["calculator"] == "quantum-espresso"
