from __future__ import annotations

from pathlib import Path

from tools.pw_dft_scf.configuration import WorkflowRunnerConfiguration
from tools.pw_dft_scf.environment import WorkflowRunnerEnvironment


class TestWorkflowRunnerConfiguration:
    def test_round_trips_the_checked_in_canonical_json(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        path = repository / "tools/pw_dft_scf/config/runner.json"
        wire = path.read_bytes()

        configuration = WorkflowRunnerConfiguration.from_json(wire)

        assert configuration.to_json() == wire
        assert configuration.qe_configuration.species[0].symbol == "Si"
        assert configuration.vasp_configuration.maximum_electronic_steps == 60

    def test_initializes_authenticated_libraries_from_the_typed_record(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        path = repository / "tools/pw_dft_scf/config/runner.json"

        environment = WorkflowRunnerEnvironment.load(path)

        assert environment.configuration == WorkflowRunnerConfiguration.from_json(
            path.read_bytes()
        )
