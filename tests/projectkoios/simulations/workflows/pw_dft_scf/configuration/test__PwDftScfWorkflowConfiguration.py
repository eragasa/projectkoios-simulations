from __future__ import annotations

import json

import pytest

from projectkoios.simulations.dft.pw.scf.events import (
    PwDftScfTaskCompleted,
    PwDftScfTaskRegistered,
)
from projectkoios.simulations.dft.pw.workflow.configuration import (
    PwDftWorkflowConfiguration,
)
from projectkoios.simulations.dft.workflow.configuration import (
    DftWorkflowConfiguration,
)
from projectkoios.simulations.library.record import (
    SimulationRecordReference,
    SimulationRepresentation,
)
from projectkoios.simulations.workflows.pw_dft_scf.configuration import (
    PwDftScfReplayConfiguration,
    PwDftScfRuntimeConfiguration,
    PwDftScfWorkflowConfiguration,
)
from projectkoios.simulations.workflows.pw_dft_scf.convergence.policy import (
    PwDftScfConvergencePolicy,
)
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfKpointConvergence,
    PwDftScfSingleCalculation,
)


class TestPwDftScfWorkflowConfiguration:
    def _simulation(self) -> SimulationRecordReference:
        return SimulationRecordReference(
            simulation_id="Si.PrimitiveUnitCell.QE.SCF.Single",
            representation=SimulationRepresentation.PW_DFT_SCF,
            schema_version=1,
            byte_size=1,
            sha256="a" * 64,
        )

    def test_inherits_the_dft_and_plane_wave_configuration_hierarchy(self) -> None:
        assert issubclass(PwDftWorkflowConfiguration, DftWorkflowConfiguration)
        assert issubclass(PwDftScfWorkflowConfiguration, PwDftWorkflowConfiguration)

    def test_round_trips_canonical_nested_json(self) -> None:
        configuration = PwDftScfWorkflowConfiguration(
            simulation=self._simulation(),
            calculation=PwDftScfSingleCalculation(campaign_id="silicon-scf-qe"),
            runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
            replay=PwDftScfReplayConfiguration(
                registration=PwDftScfTaskRegistered(
                    evaluation_id="silicon-qe-scf",
                    task_id="retained-qe-task",
                ),
                completion=PwDftScfTaskCompleted(
                    task_id="retained-qe-task",
                    output_artifact_id="workspace/runs/qe/pw.out",
                ),
            ),
            schema_version=1,
        )

        encoded = configuration.to_json()

        assert encoded.endswith(b"\n")
        assert PwDftScfWorkflowConfiguration.from_json(encoded) == configuration
        payload = json.loads(encoded)
        assert payload["calculation"]["kind"] == "single"
        assert payload["simulation"]["sha256"] == "a" * 64
        assert payload["replay"]["completion"] == {
            "output_artifact_id": "workspace/runs/qe/pw.out",
            "task_id": "retained-qe-task",
        }

    def test_rejects_a_convergence_declaration_as_a_single_calculation(self) -> None:
        policy = PwDftScfConvergencePolicy(
            tolerance_mev_per_atom=1.0,
            required_consecutive_deltas=2,
            mesh_increment=2,
            cutoff_increment_ev=50.0,
            extension_steps=2,
            maximum_mesh_density=20,
            maximum_cutoff_ev=1200.0,
            maximum_grid_points=80,
        )

        with pytest.raises(TypeError, match="SingleCalculation"):
            PwDftScfWorkflowConfiguration(
                simulation=self._simulation(),
                calculation=PwDftScfKpointConvergence(
                    campaign_id="silicon-kpoints-qe",
                    mesh_densities=(4, 6, 8),
                    policy=policy,
                ),
                runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
                replay=PwDftScfReplayConfiguration(
                    registration=PwDftScfTaskRegistered(
                        evaluation_id="silicon-qe-scf",
                        task_id="retained-qe-task",
                    ),
                    completion=PwDftScfTaskCompleted(
                        task_id="retained-qe-task",
                        output_artifact_id="workspace/runs/qe/pw.out",
                    ),
                ),
                schema_version=1,
            )

    def test_rejects_an_unknown_recipe_kind_on_the_wire(self) -> None:
        configuration = PwDftScfWorkflowConfiguration(
            simulation=self._simulation(),
            calculation=PwDftScfSingleCalculation(campaign_id="silicon-scf-qe"),
            runtime=PwDftScfRuntimeConfiguration(maximum_internal_firings=1000),
            replay=None,
            schema_version=1,
        )
        payload = configuration.to_dict()
        calculation = payload["calculation"]
        assert isinstance(calculation, dict)
        calculation["kind"] = "invented"

        with pytest.raises(ValueError, match="unsupported.*wire label"):
            PwDftScfWorkflowConfiguration.from_dict(payload)
