"""Common declared-artifact replay runner for silicon single-SCF calculations."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path

from projectkoios.integrations.quantumespresso.pw.scf import (
    integration as qe_integration,
)
from projectkoios.integrations.quantumespresso.pw.scf.workflow.configuration import (
    QePwScfWorkflowConfiguration,
)
from projectkoios.integrations.vasp.pw_dft_scf import (
    integration as vasp_integration,
)
from projectkoios.integrations.vasp.pw_dft_scf.workflow.configuration import (
    VaspPwScfWorkflowConfiguration,
)
from projectkoios.simulations.dft.pw.scf.base import (
    PwDftScfWorkflowOutcome,
)
from projectkoios.simulations.dft.pw.scf.handler import (
    ReplayPwDftScfActionHandler,
    ReplayPwDftScfTask,
)
from projectkoios.simulations.dft.pw.scf.integration import (
    PwDftScfIntegration,
)
from projectkoios.simulations.workflows.pw_dft_scf.cpn.workflow import (
    LocalPwDftScfWorkflow,
)
from tools.pw_dft_scf.configuration import (
    ProviderPwDftScfWorkflowConfiguration,
)
from tools.pw_dft_scf.environment import (
    WorkflowRunnerEnvironment,
)


@dataclass(frozen=True, slots=True)
class DeclaredScfReplayRunner:
    """Drive the shared child workflow using a configured output artifact."""

    environment: WorkflowRunnerEnvironment
    artifact_root: Path

    def replay(self, campaign_path: Path) -> PwDftScfWorkflowOutcome:
        """Replay one campaign without executing its external calculator."""
        loaded = self.environment.loader.load(campaign_path)
        replay = loaded.replay
        if replay is None:
            raise ValueError("calculation does not declare a replay artifact")
        integration = self._integration(loaded.workflow)
        evaluation_id = replay.registration.evaluation_id
        completed_task = replay.completion
        workflow = LocalPwDftScfWorkflow(
            evaluation_id=evaluation_id,
            runtime=loaded.campaign.runtime,
        )
        handler = ReplayPwDftScfActionHandler(
            integration=integration,
            tasks=(
                ReplayPwDftScfTask(
                    evaluation_id=evaluation_id,
                    task_id=completed_task.task_id,
                    output_artifact_id=completed_task.output_artifact_id,
                ),
            ),
        )
        while workflow.outcome() is None:
            actions = workflow.pending_actions()
            if len(actions) != 1:
                raise RuntimeError("replay requires exactly one pending SCF action")
            for event in handler.handle(actions[0]):
                workflow.accept(event)
        outcome = workflow.outcome()
        if outcome is None:
            raise RuntimeError("replayed workflow did not terminate")
        return outcome

    def _integration(
        self,
        workflow: ProviderPwDftScfWorkflowConfiguration,
    ) -> PwDftScfIntegration:
        """Construct the integration owned by the concrete provider subtype."""
        if type(workflow) is QePwScfWorkflowConfiguration:
            return qe_integration.QePwDftScfIntegration(
                artifact_root=self.artifact_root,
                configuration=self.environment.configuration.qe_configuration,
            )
        if type(workflow) is VaspPwScfWorkflowConfiguration:
            return vasp_integration.VaspScfIntegration(
                artifact_root=self.artifact_root,
                configuration=self.environment.configuration.vasp_configuration,
            )
        raise TypeError("unsupported provider workflow configuration")


@dataclass(frozen=True, slots=True)
class DeclaredScfReplayRunnerCommand:
    """Parse command paths and invoke `DeclaredScfReplayRunner`."""

    def run(self) -> int:
        """Print one workflow outcome reconstructed from a declared artifact."""
        parser = argparse.ArgumentParser(
            description="Replay a configured silicon single-SCF output artifact."
        )
        parser.add_argument("campaign", type=Path)
        parser.add_argument("--runner-config", required=True, type=Path)
        parser.add_argument("--artifact-root", required=True, type=Path)
        arguments = parser.parse_args()
        environment = WorkflowRunnerEnvironment.load(arguments.runner_config.resolve())
        outcome = DeclaredScfReplayRunner(
            environment=environment,
            artifact_root=arguments.artifact_root.resolve(),
        ).replay(arguments.campaign.resolve())
        if not is_dataclass(outcome):
            raise TypeError("workflow outcome must be a dataclass")
        print(json.dumps(asdict(outcome), indent=2, sort_keys=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(DeclaredScfReplayRunnerCommand().run())
