"""Calculator-selectable input integration for structural relaxation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import CalculatorInputRecord
from projectkoios.simulations.dft.pw.relaxation.base import PwDftRelaxationScope
from projectkoios.simulations.dft.pw.relaxation.capabilities import (
    PwDftRelaxationImplementationStatus,
    PwDftRelaxationIntegrationDescription,
)
from projectkoios.simulations.dft.pw.relaxation.request import PwDftRelaxationRequest
from projectkoios.simulations.structure import StructureResolution


class PwDftRelaxationIntegration(ABC):
    """Prepare one integration's exact input from common relaxation intent."""

    __slots__ = ()

    @property
    @abstractmethod
    def description(self) -> PwDftRelaxationIntegrationDescription:
        """Return reviewed integration capability and input-model metadata."""
        raise NotImplementedError

    @property
    def integration_id(self) -> CalculatorIntegrationEnum:
        """Return the stable identity from the reviewed integration description."""
        return self.description.integration_id

    @abstractmethod
    def prepare(
        self,
        request: PwDftRelaxationRequest,
        structure: StructureResolution,
    ) -> CalculatorInputRecord:
        """Prepare exact calculator-input identity from common intent."""
        raise NotImplementedError


@dataclass(frozen=True, slots=True)
class PwDftRelaxationIntegrationRegistry:
    """Resolve only installed, implemented integrations by stable identity."""

    integrations: tuple[PwDftRelaxationIntegration, ...]

    def __post_init__(self) -> None:
        if not self.integrations:
            raise ValueError("integration registry must not be empty")
        if any(
            not isinstance(item, PwDftRelaxationIntegration)
            for item in self.integrations
        ):
            raise TypeError(
                "registry values must inherit from PwDftRelaxationIntegration"
            )
        selections = tuple(
            (item.integration_id, scope)
            for item in self.integrations
            for scope in item.description.supported_scopes
        )
        if len(selections) != len(set(selections)):
            raise ValueError("integration and scope selections must be unique")
        if any(
            item.description.status
            is not (PwDftRelaxationImplementationStatus.INPUT_PREPARATION_IMPLEMENTED)
            for item in self.integrations
        ):
            raise ValueError("registry may contain only implemented integrations")

    def resolve(
        self,
        integration_id: CalculatorIntegrationEnum,
        scope: PwDftRelaxationScope,
    ) -> PwDftRelaxationIntegration:
        """Return the integration selected by calculator identity and scope."""
        if type(integration_id) is not CalculatorIntegrationEnum:
            raise TypeError("integration_id must be a CalculatorIntegrationEnum")
        if type(scope) is not PwDftRelaxationScope:
            raise TypeError("scope must be a PwDftRelaxationScope")
        for integration in self.integrations:
            if (
                integration.integration_id == integration_id
                and scope in integration.description.supported_scopes
            ):
                return integration
        raise KeyError(
            "unknown relaxation integration and scope: "
            f"{integration_id.to_wire()}/{scope.value}"
        )


@dataclass(frozen=True, slots=True)
class PwDftRelaxationInputPreparer:
    """Select one registered integration without interpreting native declarations."""

    registry: PwDftRelaxationIntegrationRegistry

    def __post_init__(self) -> None:
        if type(self.registry) is not PwDftRelaxationIntegrationRegistry:
            raise TypeError("registry must be a PwDftRelaxationIntegrationRegistry")

    def prepare(
        self,
        *,
        integration_id: CalculatorIntegrationEnum,
        request: PwDftRelaxationRequest,
        structure: StructureResolution,
    ) -> CalculatorInputRecord:
        """Select the integration and return its exact prepared inputs."""
        # Integration selection uses specification scope; occurrence identity has no
        # authority to alter scientific degrees of freedom.
        return self.registry.resolve(
            integration_id,
            request.specification.scope,
        ).prepare(request, structure)
