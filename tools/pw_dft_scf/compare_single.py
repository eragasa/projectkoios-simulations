"""Common runner for declared silicon single-SCF artifact comparison."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from projectkoios.integrations.quantumespresso.pw.scf import (
    data_extraction as qe_data_extraction,
)
from projectkoios.integrations.vasp.pw_dft_scf import (
    output_analysis as vasp_output_analysis,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pw.scf.base import (
    PwDftScfObservation,
    PwDftScfResult,
)
from projectkoios.simulations.workflows.pw_dft_scf.comparison import (
    PwDftScfComparator,
    PwDftScfComparisonAnalysis,
    PwDftScfComparisonRequest,
    PwDftScfEnergyAlignment,
    PwDftScfEnergyAlignmentDeclaration,
    PwDftScfEnergyAlignmentKind,
)
from tools.pw_dft_scf.comparison_configuration import (
    PwDftScfSingleComparisonConfiguration,
)
from tools.pw_dft_scf.configuration import (
    ExampleWorkflowReferenceResolver,
    LoadedWorkflowRunnerConfiguration,
)
from tools.pw_dft_scf.environment import WorkflowRunnerEnvironment


@dataclass(frozen=True, slots=True)
class SingleScfComparisonRunner:
    """Analyze configured output artifacts through maintained integrations."""

    environment: WorkflowRunnerEnvironment
    artifact_root: Path

    def __post_init__(self) -> None:
        if not self.artifact_root.is_dir() or self.artifact_root.is_symlink():
            raise ValueError("artifact_root must be a nonsymlink directory")

    def compare(self, comparison_path: Path) -> PwDftScfComparisonAnalysis:
        """Return one qualified comparison with no calculator execution."""
        declaration = self._configuration(comparison_path)
        left_loaded = self.environment.loader.load(
            self._campaign_path(declaration.left_campaign, comparison_path)
        )
        right_loaded = self.environment.loader.load(
            self._campaign_path(declaration.right_campaign, comparison_path)
        )
        request = PwDftScfComparisonRequest(
            comparison_id=declaration.comparison_id,
            input_alignment_id=declaration.input_alignment_id,
            left=self._alignment(
                loaded=left_loaded,
                declaration=declaration.left_alignment,
            ),
            right=self._alignment(
                loaded=right_loaded,
                declaration=declaration.right_alignment,
            ),
        )
        return PwDftScfComparator().compare(request)

    def _alignment(
        self,
        *,
        loaded: LoadedWorkflowRunnerConfiguration,
        declaration: PwDftScfEnergyAlignmentDeclaration,
    ) -> PwDftScfEnergyAlignment:
        """Analyze one declared artifact and apply declared energy treatment."""
        replay = loaded.replay
        if replay is None:
            raise ValueError("single-SCF calculation lacks a replay artifact")
        completion = replay.completion
        observation = self._analyze(
            calculator=loaded.calculator,
            artifact_id=completion.output_artifact_id,
        )
        result = PwDftScfResult(
            evaluation_id=replay.registration.evaluation_id,
            task_id=completion.task_id,
            observation=observation,
        )
        return declaration.bind(result)

    def _analyze(
        self,
        *,
        calculator: CalculatorIntegrationEnum,
        artifact_id: str,
    ) -> PwDftScfObservation:
        """Dispatch artifact analysis through its calculator owner."""
        if calculator is CalculatorIntegrationEnum.QUANTUM_ESPRESSO:
            return (
                qe_data_extraction.QeScfDataExtractor(artifact_root=self.artifact_root)
                .extract(artifact_id)
                .observation
            )
        if calculator is CalculatorIntegrationEnum.VASP:
            return vasp_output_analysis.VaspScfOutputArtifactAnalyzer(
                artifact_root=self.artifact_root
            ).analyze(artifact_id)
        raise ValueError(f"unsupported calculator: {calculator.to_wire()}")

    def _campaign_path(
        self,
        reference: str,
        comparison_path: Path,
    ) -> Path:
        """Resolve one integration declaration inside the examples boundary."""
        return ExampleWorkflowReferenceResolver(comparison_path.parent).resolve(
            reference
        )

    def _configuration(
        self,
        path: Path,
    ) -> PwDftScfSingleComparisonConfiguration:
        """Load one bounded typed single-SCF comparison declaration."""
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 100_000:
            raise ValueError("comparison declaration must be a bounded regular file")
        return PwDftScfSingleComparisonConfiguration.from_json(path.read_bytes())


@dataclass(frozen=True, slots=True)
class SingleScfComparisonRunnerCommand:
    """Parse command paths and invoke `SingleScfComparisonRunner`."""

    def run(self) -> int:
        """Print one comparison reconstructed from declared output artifacts."""
        parser = argparse.ArgumentParser(
            description="Compare configured silicon single-SCF output artifacts."
        )
        parser.add_argument("comparison", type=Path)
        parser.add_argument("--runner-config", required=True, type=Path)
        parser.add_argument("--artifact-root", required=True, type=Path)
        arguments = parser.parse_args()
        environment = WorkflowRunnerEnvironment.load(arguments.runner_config.resolve())
        analysis = SingleScfComparisonRunner(
            environment=environment,
            artifact_root=arguments.artifact_root.resolve(),
        ).compare(arguments.comparison.resolve())
        print(
            json.dumps(
                asdict(analysis),
                default=_single_comparison_json_default,
                indent=2,
                sort_keys=True,
            )
        )
        return 0


def _single_comparison_json_default(value: object) -> str:
    """Encode the one non-JSON enum carried by single-SCF analysis output."""
    if type(value) is PwDftScfEnergyAlignmentKind:
        return value.to_wire()
    raise TypeError(f"unsupported single-SCF comparison output value: {value!r}")


if __name__ == "__main__":
    raise SystemExit(SingleScfComparisonRunnerCommand().run())
