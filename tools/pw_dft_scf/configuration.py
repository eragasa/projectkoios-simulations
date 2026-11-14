"""Typed loading for shared silicon workflow-runner configuration."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from projectkoios.integrations.quantumespresso.pw.configuration import (
    QePwConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.scf.convergence.workflow import (
    QePwScfConvergenceWorkflow,
)
from projectkoios.integrations.quantumespresso.pw.scf.workflow.configuration import (
    QePwScfWorkflowConfiguration,
)
from projectkoios.integrations.vasp.pw_dft_scf.configuration import (
    VaspPwScfConfiguration,
)
from projectkoios.integrations.vasp.pw_dft_scf.convergence.workflow import (
    VaspPwScfConvergenceWorkflow,
)
from projectkoios.integrations.vasp.pw_dft_scf.workflow.configuration import (
    VaspPwScfWorkflowConfiguration,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pw.scf.request import PwDftScfRequest
from projectkoios.simulations.dft.pw.scf.specification import PwDftScfSpecification
from projectkoios.simulations.library import SimulationLibrary
from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue
from projectkoios.simulations.serialization.json_mapping import TypedJsonMappingCodec
from projectkoios.simulations.structure.library import (
    StructureLibrary,
    StructureResolution,
)
from projectkoios.simulations.workflows.pw_dft_scf.configuration import (
    PwDftScfCampaignConfiguration,
    PwDftScfReplayConfiguration,
)
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfCampaignEnum,
    PwDftScfCampaignKind,
    PwDftScfSingleCalculation,
)

type ProviderPwDftScfWorkflowConfiguration = (
    QePwScfWorkflowConfiguration
    | VaspPwScfWorkflowConfiguration
    | QePwScfConvergenceWorkflow
    | VaspPwScfConvergenceWorkflow
)

_SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class WorkflowCatalogReference(BaseTypedRecord):
    """Authenticate one repository-relative workflow catalog."""

    path: str
    byte_size: int
    sha256: str

    def __post_init__(self) -> None:
        if (
            type(self.path) is not str
            or not self.path
            or self.path != self.path.strip()
        ):
            raise ValueError("path must be a nonempty stripped string")
        if Path(self.path).is_absolute():
            raise ValueError("path must be repository-relative")
        if type(self.byte_size) is not int or self.byte_size <= 0:
            raise ValueError("byte_size must be a positive integer")
        if type(self.sha256) is not str or not _SHA256.fullmatch(self.sha256):
            raise ValueError("sha256 must be lowercase hexadecimal")

    def resolve(self, root: Path) -> Path:
        """Resolve and authenticate this catalog beneath the repository root."""
        path = (root / self.path).resolve()
        repository_root = root.parent.parent.parent
        if not path.is_relative_to(repository_root):
            raise ValueError("catalog path escapes the repository root")
        if not path.is_file() or path.is_symlink():
            raise ValueError("catalog path must identify a regular file")
        wire = path.read_bytes()
        if len(wire) != self.byte_size:
            raise ValueError("catalog byte size does not match its reference")
        if hashlib.sha256(wire).hexdigest() != self.sha256:
            raise ValueError("catalog SHA-256 does not match its reference")
        return path

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "byte_size": self.byte_size,
            "path": self.path,
            "sha256": self.sha256,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {"byte_size", "path", "sha256"}:
            raise ValueError("workflow catalog reference fields do not match")
        byte_size = values["byte_size"]
        path = values["path"]
        sha256 = values["sha256"]
        if type(byte_size) is not int:
            raise TypeError("byte_size must be a built-in integer")
        if type(path) is not str:
            raise TypeError("path must be a built-in string")
        if type(sha256) is not str:
            raise TypeError("sha256 must be a built-in string")
        return cls(path=path, byte_size=byte_size, sha256=sha256)


@dataclass(frozen=True, slots=True)
class WorkflowRunnerConfiguration(BaseTypedRecord):
    """Own authenticated catalogs and provider input-assembly configuration."""

    structure_catalog: WorkflowCatalogReference
    simulation_catalog: WorkflowCatalogReference
    qe_configuration: QePwConfiguration
    vasp_configuration: VaspPwScfConfiguration
    schema_version: int

    def __post_init__(self) -> None:
        if type(self.structure_catalog) is not WorkflowCatalogReference:
            raise TypeError("structure_catalog must be a WorkflowCatalogReference")
        if type(self.simulation_catalog) is not WorkflowCatalogReference:
            raise TypeError("simulation_catalog must be a WorkflowCatalogReference")
        if type(self.qe_configuration) is not QePwConfiguration:
            raise TypeError("qe_configuration must be a QePwConfiguration")
        if type(self.vasp_configuration) is not VaspPwScfConfiguration:
            raise TypeError("vasp_configuration must be a VaspPwScfConfiguration")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("schema_version must equal 1")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "qe_configuration": self.qe_configuration.to_dict(),
            "schema_version": self.schema_version,
            "simulation_catalog": self.simulation_catalog.to_dict(),
            "structure_catalog": self.structure_catalog.to_dict(),
            "vasp_configuration": self.vasp_configuration.to_dict(),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        expected = {
            "qe_configuration",
            "schema_version",
            "simulation_catalog",
            "structure_catalog",
            "vasp_configuration",
        }
        if set(values) != expected:
            raise ValueError("workflow runner configuration fields do not match")
        qe_configuration = values["qe_configuration"]
        schema_version = values["schema_version"]
        simulation_catalog = values["simulation_catalog"]
        structure_catalog = values["structure_catalog"]
        vasp_configuration = values["vasp_configuration"]
        if not isinstance(qe_configuration, Mapping):
            raise TypeError("qe_configuration must be a mapping")
        if type(schema_version) is not int:
            raise TypeError("schema_version must be a built-in integer")
        if not isinstance(simulation_catalog, Mapping):
            raise TypeError("simulation_catalog must be a mapping")
        if not isinstance(structure_catalog, Mapping):
            raise TypeError("structure_catalog must be a mapping")
        if not isinstance(vasp_configuration, Mapping):
            raise TypeError("vasp_configuration must be a mapping")
        return cls(
            structure_catalog=WorkflowCatalogReference.from_dict(structure_catalog),
            simulation_catalog=WorkflowCatalogReference.from_dict(simulation_catalog),
            qe_configuration=QePwConfiguration.from_dict(qe_configuration),
            vasp_configuration=VaspPwScfConfiguration.from_dict(vasp_configuration),
            schema_version=schema_version,
        )


@dataclass(frozen=True, slots=True)
class ExampleWorkflowReferenceResolver:
    """Resolve one declaration reference inside the workflow-example boundary."""

    base_directory: Path

    def resolve(self, reference: str) -> Path:
        """Return one bounded example path without implicit working directories."""
        resolved_base = self.base_directory.resolve()
        example_root = next(
            (
                candidate
                for candidate in (resolved_base, *resolved_base.parents)
                if candidate.name == "workflows" and candidate.parent.name == "examples"
            ),
            None,
        )
        if example_root is None:
            raise ValueError("base directory is outside examples/workflows")
        resolved = (resolved_base / reference).resolve()
        if not resolved.is_relative_to(example_root):
            raise ValueError("example reference escapes examples/workflows")
        return resolved


@dataclass(frozen=True, slots=True)
class LoadedWorkflowRunnerConfiguration:
    """Preserve one provider-owned workflow configuration and resolved science."""

    workflow: ProviderPwDftScfWorkflowConfiguration
    campaign: PwDftScfCampaignConfiguration
    structure_id: str
    structure: StructureResolution

    @property
    def calculator(self) -> CalculatorIntegrationEnum:
        """Return the provider selected by the concrete workflow subtype."""
        if type(self.workflow) in {
            QePwScfWorkflowConfiguration,
            QePwScfConvergenceWorkflow,
        }:
            return CalculatorIntegrationEnum.QUANTUM_ESPRESSO
        if type(self.workflow) in {
            VaspPwScfWorkflowConfiguration,
            VaspPwScfConvergenceWorkflow,
        }:
            return CalculatorIntegrationEnum.VASP
        raise TypeError("workflow must use a supported provider configuration")

    @property
    def replay(self) -> PwDftScfReplayConfiguration | None:
        """Return the calculator-neutral retained replay correlation."""
        if type(self.workflow) is QePwScfWorkflowConfiguration:
            return self.workflow.replay
        if type(self.workflow) is VaspPwScfWorkflowConfiguration:
            return self.workflow.replay
        return None


@dataclass(frozen=True, slots=True)
class WorkflowRunnerConfigurationLoader:
    """Resolve provider workflow documents through authenticated libraries."""

    structure_library: StructureLibrary
    simulation_library: SimulationLibrary

    def __post_init__(self) -> None:
        if type(self.structure_library) is not StructureLibrary:
            raise TypeError("structure_library must be a StructureLibrary")
        if type(self.simulation_library) is not SimulationLibrary:
            raise TypeError("simulation_library must be a SimulationLibrary")

    def load(self, campaign_path: Path) -> LoadedWorkflowRunnerConfiguration:
        """Resolve one provider-owned workflow into scientific configuration."""
        workflow = self._workflow_configuration(campaign_path)
        resolution = self.simulation_library.resolve_unique(
            workflow.simulation.simulation_id,
            structure_library=self.structure_library,
        )
        if resolution.record.reference != workflow.simulation:
            raise ValueError(
                "workflow simulation reference must match authenticated catalog bytes"
            )
        if type(resolution.specification) is not PwDftScfSpecification:
            raise ValueError("workflow simulation must be a PW-DFT SCF specification")
        base_request = PwDftScfRequest(
            evaluation_id=f"{workflow.campaign_id()}-base",
            specification=resolution.specification,
        )
        calculator = (
            CalculatorIntegrationEnum.QUANTUM_ESPRESSO
            if type(workflow)
            in {QePwScfWorkflowConfiguration, QePwScfConvergenceWorkflow}
            else CalculatorIntegrationEnum.VASP
        )
        campaign = PwDftScfCampaignConfiguration(
            integration_id=calculator,
            recipe=workflow.bind(base_request),
            runtime=workflow.runtime,
        )
        return LoadedWorkflowRunnerConfiguration(
            workflow=workflow,
            campaign=campaign,
            structure_id=resolution.structure.record.structure_id,
            structure=resolution.structure,
        )

    def _workflow_configuration(
        self,
        path: Path,
    ) -> ProviderPwDftScfWorkflowConfiguration:
        """Read one canonical provider-specialized workflow document."""
        if not path.is_file() or path.is_symlink():
            raise ValueError("configuration path must be a regular nonsymlink file")
        if path.stat().st_size > 1_000_000:
            raise ValueError("configuration file exceeds the byte limit")
        wire = path.read_bytes()
        values = TypedJsonMappingCodec().deserialize(wire)
        calculator = values.get("calculator")
        if type(calculator) is not str:
            raise TypeError("calculator must be a built-in string")
        workflow = values.get("workflow")
        if not isinstance(workflow, dict):
            raise TypeError("workflow must be a mapping")
        declaration = workflow.get("calculation", workflow.get("convergence"))
        if not isinstance(declaration, dict):
            raise TypeError("workflow declaration must be a mapping")
        declaration_kind = declaration.get("kind")
        if type(declaration_kind) is not str:
            raise TypeError("workflow declaration kind must be a built-in string")
        campaign = PwDftScfCampaignEnum.from_wire(declaration_kind)
        is_single = PwDftScfCampaignKind[campaign] is PwDftScfSingleCalculation
        calculator_type = CalculatorIntegrationEnum.from_wire(calculator)
        if calculator_type is CalculatorIntegrationEnum.QUANTUM_ESPRESSO:
            if is_single:
                return QePwScfWorkflowConfiguration.from_json(wire)
            return QePwScfConvergenceWorkflow.from_json(wire)
        if calculator_type is CalculatorIntegrationEnum.VASP:
            if is_single:
                return VaspPwScfWorkflowConfiguration.from_json(wire)
            return VaspPwScfConvergenceWorkflow.from_json(wire)
        raise ValueError("workflow calculator integration is not supported")
