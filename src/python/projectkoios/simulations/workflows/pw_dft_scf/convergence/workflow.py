"""Calculator-neutral plane-wave DFT SCF convergence workflow."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.simulations.dft.pw.scf.base import PwDftScfObject
from projectkoios.simulations.dft.pw.scf.request import PwDftScfRequest
from projectkoios.simulations.dft.pw.workflow.configuration import (
    PwDftWorkflowConfiguration,
)
from projectkoios.simulations.library.record import (
    SimulationRecordReference,
    SimulationRepresentation,
)
from projectkoios.simulations.serialization import SerializableValue
from projectkoios.simulations.workflows.pw_dft_scf.configuration import (
    PwDftScfRuntimeConfiguration,
)
from projectkoios.simulations.workflows.pw_dft_scf.recipe import (
    PwDftScfCampaignEnum,
    PwDftScfCampaignKind,
    PwDftScfConvergenceGrid,
    PwDftScfEncutConvergence,
    PwDftScfKpointConvergence,
    PwDftScfRecipe,
)

type PwDftScfConvergence = (
    PwDftScfKpointConvergence | PwDftScfEncutConvergence | PwDftScfConvergenceGrid
)


@dataclass(frozen=True, slots=True)
class PwDftScfConvergenceWorkflow(
    PwDftWorkflowConfiguration,
    PwDftScfObject,
):
    """Own one calculator-neutral SCF convergence campaign."""

    simulation: SimulationRecordReference
    convergence: PwDftScfConvergence
    runtime: PwDftScfRuntimeConfiguration
    schema_version: int

    def __post_init__(self) -> None:
        if type(self.simulation) is not SimulationRecordReference:
            raise TypeError("simulation must be a SimulationRecordReference")
        if self.simulation.representation is not SimulationRepresentation.PW_DFT_SCF:
            raise ValueError("simulation must identify a PW-DFT SCF record")
        if type(self.convergence) not in {
            PwDftScfKpointConvergence,
            PwDftScfEncutConvergence,
            PwDftScfConvergenceGrid,
        }:
            raise TypeError("convergence must be an SCF convergence declaration")
        if type(self.runtime) is not PwDftScfRuntimeConfiguration:
            raise TypeError("runtime must be a PwDftScfRuntimeConfiguration")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("schema_version must equal 1")

    def campaign_id(self) -> str:
        """Return the identity of the declared convergence campaign."""
        return self.convergence.campaign_id

    def bind(self, base_request: PwDftScfRequest) -> PwDftScfRecipe:
        """Bind the convergence declaration to one exact base request."""
        return self.convergence.bind(base_request)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "convergence": self.convergence.to_dict(),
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
            "convergence",
            "runtime",
            "schema_version",
            "simulation",
        }:
            raise ValueError("SCF convergence workflow fields do not match")
        convergence = values["convergence"]
        runtime = values["runtime"]
        schema_version = values["schema_version"]
        simulation = values["simulation"]
        if not isinstance(convergence, Mapping):
            raise TypeError("convergence must be a mapping")
        if not isinstance(runtime, Mapping):
            raise TypeError("runtime must be a mapping")
        if type(schema_version) is not int:
            raise TypeError("schema_version must be a built-in integer")
        if not isinstance(simulation, Mapping):
            raise TypeError("simulation must be a mapping")
        kind_value = convergence.get("kind")
        if type(kind_value) is not str:
            raise TypeError("convergence kind must be a built-in string")
        kind = PwDftScfCampaignEnum.from_wire(kind_value)
        declaration_class = PwDftScfCampaignKind[kind]
        if declaration_class is PwDftScfKpointConvergence:
            declaration: PwDftScfConvergence = PwDftScfKpointConvergence.from_dict(
                convergence
            )
        elif declaration_class is PwDftScfEncutConvergence:
            declaration = PwDftScfEncutConvergence.from_dict(convergence)
        elif declaration_class is PwDftScfConvergenceGrid:
            declaration = PwDftScfConvergenceGrid.from_dict(convergence)
        else:
            raise ValueError("single calculation is not a convergence workflow")
        return cls(
            simulation=SimulationRecordReference.from_dict(simulation),
            convergence=declaration,
            runtime=PwDftScfRuntimeConfiguration.from_dict(runtime),
            schema_version=schema_version,
        )


__all__ = (
    "PwDftScfConvergence",
    "PwDftScfConvergenceWorkflow",
)
