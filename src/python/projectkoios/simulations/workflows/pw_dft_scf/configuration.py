"""Configuration boundaries for calculator-neutral SCF campaigns."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.dft.pw.scf.base import PwDftScfObject
from projectkoios.simulations.dft.pw.scf.events import (
    PwDftScfTaskCompleted,
    PwDftScfTaskRegistered,
)
from projectkoios.simulations.dft.pw.scf.request import PwDftScfRequest
from projectkoios.simulations.dft.pw.workflow.configuration import (
    PwDftWorkflowConfiguration,
)
from projectkoios.simulations.library.record import (
    SimulationRecordReference,
    SimulationRepresentation,
)
from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfCampaignEnum,
    PwDftScfCampaignKind,
    PwDftScfRecipe,
    PwDftScfSingleCalculation,
)


@dataclass(frozen=True, slots=True)
class PwDftScfRuntimeConfiguration(PwDftScfObject, BaseTypedRecord):
    """Bound engine-local progress independently of calculator execution policy."""

    maximum_internal_firings: int = 1000

    def __post_init__(self) -> None:
        if (
            type(self.maximum_internal_firings) is not int
            or self.maximum_internal_firings <= 0
        ):
            raise ValueError("maximum_internal_firings must be a positive integer")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {"maximum_internal_firings": self.maximum_internal_firings}

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {"maximum_internal_firings"}:
            raise ValueError("runtime configuration fields do not match")
        maximum_internal_firings = values["maximum_internal_firings"]
        if type(maximum_internal_firings) is not int:
            raise TypeError("maximum_internal_firings must be a built-in integer")
        return cls(maximum_internal_firings=maximum_internal_firings)


@dataclass(frozen=True, slots=True)
class PwDftScfReplayConfiguration(PwDftScfObject, BaseTypedRecord):
    """Correlate one registered SCF occurrence with its retained completion."""

    registration: PwDftScfTaskRegistered
    completion: PwDftScfTaskCompleted

    def __post_init__(self) -> None:
        if type(self.registration) is not PwDftScfTaskRegistered:
            raise TypeError("registration must be a PwDftScfTaskRegistered")
        if type(self.completion) is not PwDftScfTaskCompleted:
            raise TypeError("completion must be a PwDftScfTaskCompleted")
        if self.registration.task_id != self.completion.task_id:
            raise ValueError("registration and completion task identities must match")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "completion": {
                "output_artifact_id": self.completion.output_artifact_id,
                "task_id": self.completion.task_id,
            },
            "registration": {
                "evaluation_id": self.registration.evaluation_id,
                "task_id": self.registration.task_id,
            },
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {"completion", "registration"}:
            raise ValueError("replay configuration fields do not match")
        completion = values["completion"]
        registration = values["registration"]
        if not isinstance(completion, Mapping):
            raise TypeError("completion must be a mapping")
        if not isinstance(registration, Mapping):
            raise TypeError("registration must be a mapping")
        if set(completion) != {"output_artifact_id", "task_id"}:
            raise ValueError("completion fields do not match")
        if set(registration) != {"evaluation_id", "task_id"}:
            raise ValueError("registration fields do not match")
        output_artifact_id = completion["output_artifact_id"]
        completion_task_id = completion["task_id"]
        evaluation_id = registration["evaluation_id"]
        registration_task_id = registration["task_id"]
        if type(output_artifact_id) is not str:
            raise TypeError("output_artifact_id must be a built-in string")
        if type(completion_task_id) is not str:
            raise TypeError("completion task_id must be a built-in string")
        if type(evaluation_id) is not str:
            raise TypeError("evaluation_id must be a built-in string")
        if type(registration_task_id) is not str:
            raise TypeError("registration task_id must be a built-in string")
        return cls(
            registration=PwDftScfTaskRegistered(
                evaluation_id=evaluation_id,
                task_id=registration_task_id,
            ),
            completion=PwDftScfTaskCompleted(
                task_id=completion_task_id,
                output_artifact_id=output_artifact_id,
            ),
        )


@dataclass(frozen=True, slots=True)
class PwDftScfWorkflowConfiguration(
    PwDftWorkflowConfiguration,
    PwDftScfObject,
):
    """Own the calculator-neutral definition of one plane-wave DFT SCF workflow."""

    simulation: SimulationRecordReference
    calculation: PwDftScfSingleCalculation
    runtime: PwDftScfRuntimeConfiguration
    replay: PwDftScfReplayConfiguration | None
    schema_version: int

    def __post_init__(self) -> None:
        if type(self.simulation) is not SimulationRecordReference:
            raise TypeError("simulation must be a SimulationRecordReference")
        if self.simulation.representation is not SimulationRepresentation.PW_DFT_SCF:
            raise ValueError("simulation must identify a PW-DFT SCF record")
        if type(self.calculation) is not PwDftScfSingleCalculation:
            raise TypeError("calculation must be a PwDftScfSingleCalculation")
        if type(self.runtime) is not PwDftScfRuntimeConfiguration:
            raise TypeError("runtime must be a PwDftScfRuntimeConfiguration")
        if (
            self.replay is not None
            and type(self.replay) is not PwDftScfReplayConfiguration
        ):
            raise TypeError("replay must be a PwDftScfReplayConfiguration or None")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("schema_version must equal 1")

    def campaign_id(self) -> str:
        """Return the identity of the declared single calculation."""
        return self.calculation.campaign_id

    def bind(self, base_request: PwDftScfRequest) -> PwDftScfRecipe:
        """Bind the declared calculation to one exact base request."""
        return self.calculation.bind(base_request)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "calculation": self.calculation.to_dict(),
            "replay": None if self.replay is None else self.replay.to_dict(),
            "runtime": self.runtime.to_dict(),
            "schema_version": self.schema_version,
            "simulation": self.simulation.to_dict(),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {
            "calculation",
            "replay",
            "runtime",
            "schema_version",
            "simulation",
        }:
            raise ValueError("PW-DFT SCF workflow configuration fields do not match")
        calculation = values["calculation"]
        replay = values["replay"]
        runtime = values["runtime"]
        schema_version = values["schema_version"]
        simulation = values["simulation"]
        if not isinstance(calculation, Mapping):
            raise TypeError("calculation must be a mapping")
        kind_value = calculation.get("kind")
        if type(kind_value) is not str:
            raise TypeError("calculation kind must be a built-in string")
        kind = PwDftScfCampaignEnum.from_wire(kind_value)
        if PwDftScfCampaignKind[kind] is not PwDftScfSingleCalculation:
            raise ValueError("calculation must identify one single SCF calculation")
        if replay is not None and not isinstance(replay, Mapping):
            raise TypeError("replay must be a mapping or None")
        if not isinstance(runtime, Mapping):
            raise TypeError("runtime must be a mapping")
        if type(schema_version) is not int:
            raise TypeError("schema_version must be a built-in integer")
        if not isinstance(simulation, Mapping):
            raise TypeError("simulation must be a mapping")
        return cls(
            simulation=SimulationRecordReference.from_dict(simulation),
            calculation=PwDftScfSingleCalculation.from_dict(calculation),
            runtime=PwDftScfRuntimeConfiguration.from_dict(runtime),
            replay=(
                None
                if replay is None
                else PwDftScfReplayConfiguration.from_dict(replay)
            ),
            schema_version=schema_version,
        )


@dataclass(frozen=True, slots=True)
class PwDftScfCampaignConfiguration(PwDftScfObject):
    """Bind a resolved scientific recipe to one registered calculator integration."""

    integration_id: CalculatorIntegrationEnum
    recipe: PwDftScfRecipe
    runtime: PwDftScfRuntimeConfiguration

    def __post_init__(self) -> None:
        if type(self.integration_id) is not CalculatorIntegrationEnum:
            raise TypeError("integration_id must be a CalculatorIntegrationEnum")
        if not isinstance(self.recipe, PwDftScfRecipe):
            raise TypeError("recipe must inherit from PwDftScfRecipe")
        if type(self.runtime) is not PwDftScfRuntimeConfiguration:
            raise TypeError("runtime must be a PwDftScfRuntimeConfiguration")
