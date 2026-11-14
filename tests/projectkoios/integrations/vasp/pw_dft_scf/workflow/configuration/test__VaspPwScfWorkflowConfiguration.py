from __future__ import annotations

from projectkoios.integrations.vasp.pw_dft_scf.workflow.configuration import (
    VaspPwScfWorkflowConfiguration,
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


class TestVaspPwScfWorkflowConfiguration:
    def test_round_trips_provider_owned_workflow_identity(self) -> None:
        configuration = VaspPwScfWorkflowConfiguration(
            simulation=SimulationRecordReference(
                simulation_id="Si.PrimitiveUnitCell.VASP.SCF.Single",
                representation=SimulationRepresentation.PW_DFT_SCF,
                schema_version=1,
                byte_size=1,
                sha256="a" * 64,
            ),
            calculation=PwDftScfSingleCalculation(campaign_id="silicon-scf-vasp"),
            runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
            replay=None,
            schema_version=1,
        )

        assert issubclass(
            VaspPwScfWorkflowConfiguration,
            PwDftScfWorkflowConfiguration,
        )
        assert VaspPwScfWorkflowConfiguration.__module__.startswith(
            "projectkoios.integrations.vasp"
        )
        assert (
            VaspPwScfWorkflowConfiguration.from_json(configuration.to_json())
            == configuration
        )
        assert configuration.to_dict()["calculator"] == "vasp"
