"""Common configured environment for silicon SCF repository tools."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from projectkoios.simulations.library import SimulationLibraryManifestLoader
from tools.pw_dft_scf.configuration import (
    WorkflowRunnerConfiguration,
    WorkflowRunnerConfigurationLoader,
)
from tools.pw_dft_scf.structure_repository import (
    WorkflowStructureLibraryLoader,
)


@dataclass(frozen=True, slots=True)
class WorkflowRunnerEnvironment:
    """Resolve runner-owned repositories from canonical typed configuration."""

    configuration_path: Path
    configuration: WorkflowRunnerConfiguration
    loader: WorkflowRunnerConfigurationLoader

    @classmethod
    def load(cls, configuration_path: Path) -> WorkflowRunnerEnvironment:
        """Construct the common environment from canonical JSON bytes."""
        if not configuration_path.is_file() or configuration_path.is_symlink():
            raise ValueError("runner configuration must be a regular file")
        if configuration_path.stat().st_size > 100_000:
            raise ValueError("runner configuration exceeds the byte limit")
        configuration = WorkflowRunnerConfiguration.from_json(
            configuration_path.read_bytes()
        )
        root = configuration_path.parent.resolve()
        structure_catalog_path = configuration.structure_catalog.resolve(root)
        simulation_catalog_path = configuration.simulation_catalog.resolve(root)
        return cls(
            configuration_path=configuration_path.resolve(),
            configuration=configuration,
            loader=WorkflowRunnerConfigurationLoader(
                structure_library=WorkflowStructureLibraryLoader(
                    manifest_path=structure_catalog_path
                ).load(),
                simulation_library=SimulationLibraryManifestLoader(
                    manifest_path=simulation_catalog_path,
                    expected_sha256=configuration.simulation_catalog.sha256,
                    expected_byte_size=configuration.simulation_catalog.byte_size,
                ).load(),
            ),
        )
