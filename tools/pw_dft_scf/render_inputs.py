"""Common calculator-input preparation runner for silicon SCF campaigns."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from projectkoios.integrations.quantumespresso.pw.scf import (
    preparation as qe_preparation,
)
from projectkoios.integrations.quantumespresso.pw.scf.convergence.workflow import (
    QePwScfConvergenceWorkflow,
)
from projectkoios.integrations.quantumespresso.pw.scf.workflow.configuration import (
    QePwScfWorkflowConfiguration,
)
from projectkoios.integrations.vasp.pw_dft_scf.convergence.workflow import (
    VaspPwScfConvergenceWorkflow,
)
from projectkoios.integrations.vasp.pw_dft_scf.preparation import (
    VaspScfInputPreparer,
)
from projectkoios.integrations.vasp.pw_dft_scf.workflow.configuration import (
    VaspPwScfWorkflowConfiguration,
)
from projectkoios.simulations.calculator_input import CalculatorInputRecord
from tools.pw_dft_scf.environment import (
    WorkflowRunnerEnvironment,
)


@dataclass(frozen=True, slots=True)
class CalculatorInputPreparationRunner:
    """Prepare one campaign through a source-controlled integration."""

    environment: WorkflowRunnerEnvironment

    def render(self, campaign_path: Path, output_directory: Path) -> tuple[Path, ...]:
        """Write deterministic calculator inputs and return their paths."""
        loaded = self.environment.loader.load(campaign_path)
        request = loaded.campaign.recipe.base_request
        workflow = loaded.workflow
        if (
            type(workflow) is QePwScfWorkflowConfiguration
            or type(workflow) is QePwScfConvergenceWorkflow
        ):
            prepared_input = qe_preparation.QeScfInputPreparer(
                configuration=self.environment.configuration.qe_configuration
            ).prepare(request, loaded.structure)
        elif (
            type(workflow) is VaspPwScfWorkflowConfiguration
            or type(workflow) is VaspPwScfConvergenceWorkflow
        ):
            prepared_input = VaspScfInputPreparer(
                configuration=self.environment.configuration.vasp_configuration
            ).prepare(request, loaded.structure)
        else:
            raise TypeError("unsupported provider workflow configuration")
        return self._write_prepared_input(prepared_input, output_directory)

    def _write_prepared_input(
        self,
        prepared_input: CalculatorInputRecord,
        output_directory: Path,
    ) -> tuple[Path, ...]:
        """Write exact prepared inputs without resolving external dependencies."""
        output_directory.mkdir(parents=True, exist_ok=True)
        if output_directory.is_symlink():
            raise ValueError("output_directory must not be a symlink")
        paths: list[Path] = []
        for artifact in prepared_input.artifacts:
            destination = output_directory / artifact.filename
            destination.write_bytes(artifact.content)
            paths.append(destination)
        metadata_path = output_directory / "calculator-input-record.json"
        metadata_path.write_bytes(prepared_input.canonical_bytes)
        paths.append(metadata_path)
        return tuple(paths)


@dataclass(frozen=True, slots=True)
class CalculatorInputPreparationRunnerCommand:
    """Parse paths and invoke `CalculatorInputPreparationRunner`."""

    def run(self) -> int:
        """Render one campaign selected entirely by reviewed configuration."""
        parser = argparse.ArgumentParser(
            description="Render configured silicon single-SCF calculator inputs."
        )
        parser.add_argument("campaign", type=Path)
        parser.add_argument("--runner-config", required=True, type=Path)
        parser.add_argument("--output", required=True, type=Path)
        arguments = parser.parse_args()
        environment = WorkflowRunnerEnvironment.load(arguments.runner_config.resolve())
        paths = CalculatorInputPreparationRunner(environment=environment).render(
            campaign_path=arguments.campaign.resolve(),
            output_directory=arguments.output.resolve(),
        )
        for path in paths:
            print(path)
        return 0


if __name__ == "__main__":
    raise SystemExit(CalculatorInputPreparationRunnerCommand().run())
