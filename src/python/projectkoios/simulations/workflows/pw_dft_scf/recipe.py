"""Scientific recipes for single and converged plane-wave DFT SCF studies."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Self

from projectkoios.simulations.dft.pw.scf.base import PwDftScfObject
from projectkoios.simulations.dft.pw.scf.request import PwDftScfRequest
from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue
from projectkoios.simulations.typing import StrWireEnum
from projectkoios.simulations.workflows.pw_dft_scf.convergence.base import (
    PwDftScfConvergenceCoordinate,
)
from projectkoios.simulations.workflows.pw_dft_scf.convergence.policy import (
    PwDftScfConvergencePolicy,
)


class PwDftScfCampaignEnum(StrWireEnum):
    """Identify one closed SCF campaign declaration on the JSON wire."""

    SINGLE = "single"
    KPOINT = "kpoint"
    ENCUT = "encut"
    GRID = "grid"


class PwDftScfCampaignPlan(PwDftScfObject, BaseTypedRecord, ABC):
    """Bind one declared SCF campaign to an exact base request."""

    __slots__ = ()

    @abstractmethod
    def bind(self, base_request: PwDftScfRequest) -> PwDftScfRecipe:
        """Bind this plan to one exact calculator-neutral base request."""


@dataclass(frozen=True, slots=True)
class PwDftScfSingleCalculation(PwDftScfCampaignPlan):
    """Declare one SCF calculation without a convergence search."""

    campaign_id: str

    def __post_init__(self) -> None:
        _validate_campaign_id(self.campaign_id)

    def bind(self, base_request: PwDftScfRequest) -> PwDftScfRecipe:
        return PwDftScfSingleCalculationRecipe(
            campaign_id=self.campaign_id,
            base_request=base_request,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "campaign_id": self.campaign_id,
            "kind": PwDftScfCampaignEnum.SINGLE.to_wire(),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {"campaign_id", "kind"}:
            raise ValueError("single-calculation fields do not match")
        campaign_id = values["campaign_id"]
        kind = values["kind"]
        if type(campaign_id) is not str:
            raise TypeError("campaign_id must be a built-in string")
        if type(kind) is not str:
            raise TypeError("kind must be a built-in string")
        if PwDftScfCampaignEnum.from_wire(kind) is not PwDftScfCampaignEnum.SINGLE:
            raise ValueError("kind must identify a single calculation")
        return cls(campaign_id=campaign_id)


@dataclass(frozen=True, slots=True)
class PwDftScfKpointConvergence(PwDftScfCampaignPlan):
    """Declare a cubic k-point convergence study."""

    campaign_id: str
    mesh_densities: tuple[int, ...]
    policy: PwDftScfConvergencePolicy

    def __post_init__(self) -> None:
        _validate_campaign_id(self.campaign_id)
        _validate_axis(self.mesh_densities, "mesh_densities")
        if any(type(value) is not int for value in self.mesh_densities):
            raise TypeError("mesh_densities must contain integers")
        if type(self.policy) is not PwDftScfConvergencePolicy:
            raise TypeError("policy must be a PwDftScfConvergencePolicy")

    def bind(self, base_request: PwDftScfRequest) -> PwDftScfRecipe:
        return PwDftScfKpointConvergenceRecipe(
            campaign_id=self.campaign_id,
            base_request=base_request,
            mesh_densities=self.mesh_densities,
            policy=self.policy,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "campaign_id": self.campaign_id,
            "kind": PwDftScfCampaignEnum.KPOINT.to_wire(),
            "mesh_densities": self.mesh_densities,
            "policy": self.policy.to_dict(),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {"campaign_id", "kind", "mesh_densities", "policy"}:
            raise ValueError("k-point convergence fields do not match")
        campaign_id = values["campaign_id"]
        kind = values["kind"]
        mesh_densities = values["mesh_densities"]
        policy = values["policy"]
        if type(campaign_id) is not str:
            raise TypeError("campaign_id must be a built-in string")
        if type(kind) is not str:
            raise TypeError("kind must be a built-in string")
        if PwDftScfCampaignEnum.from_wire(kind) is not PwDftScfCampaignEnum.KPOINT:
            raise ValueError("kind must identify k-point convergence")
        if not isinstance(mesh_densities, list):
            raise TypeError("mesh_densities must be a list")
        typed_mesh_densities: list[int] = []
        for value in mesh_densities:
            if type(value) is not int:
                raise TypeError("mesh_densities must contain built-in integers")
            typed_mesh_densities.append(value)
        if not isinstance(policy, Mapping):
            raise TypeError("policy must be a mapping")
        return cls(
            campaign_id=campaign_id,
            mesh_densities=tuple(typed_mesh_densities),
            policy=PwDftScfConvergencePolicy.from_dict(policy),
        )


@dataclass(frozen=True, slots=True)
class PwDftScfEncutConvergence(PwDftScfCampaignPlan):
    """Declare a wavefunction-cutoff convergence study."""

    campaign_id: str
    wavefunction_cutoffs_ev: tuple[float, ...]
    policy: PwDftScfConvergencePolicy

    def __post_init__(self) -> None:
        _validate_campaign_id(self.campaign_id)
        _validate_axis(self.wavefunction_cutoffs_ev, "wavefunction_cutoffs_ev")
        if any(type(value) is not float for value in self.wavefunction_cutoffs_ev):
            raise TypeError("wavefunction_cutoffs_ev must contain floats")
        if type(self.policy) is not PwDftScfConvergencePolicy:
            raise TypeError("policy must be a PwDftScfConvergencePolicy")

    def bind(self, base_request: PwDftScfRequest) -> PwDftScfRecipe:
        return PwDftScfEncutConvergenceRecipe(
            campaign_id=self.campaign_id,
            base_request=base_request,
            wavefunction_cutoffs_ev=self.wavefunction_cutoffs_ev,
            policy=self.policy,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "campaign_id": self.campaign_id,
            "kind": PwDftScfCampaignEnum.ENCUT.to_wire(),
            "policy": self.policy.to_dict(),
            "wavefunction_cutoffs_ev": self.wavefunction_cutoffs_ev,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {
            "campaign_id",
            "kind",
            "policy",
            "wavefunction_cutoffs_ev",
        }:
            raise ValueError("ENCUT convergence fields do not match")
        campaign_id = values["campaign_id"]
        kind = values["kind"]
        policy = values["policy"]
        wavefunction_cutoffs_ev = values["wavefunction_cutoffs_ev"]
        if type(campaign_id) is not str:
            raise TypeError("campaign_id must be a built-in string")
        if type(kind) is not str:
            raise TypeError("kind must be a built-in string")
        if PwDftScfCampaignEnum.from_wire(kind) is not PwDftScfCampaignEnum.ENCUT:
            raise ValueError("kind must identify ENCUT convergence")
        if not isinstance(wavefunction_cutoffs_ev, list):
            raise TypeError("wavefunction_cutoffs_ev must be a list")
        typed_wavefunction_cutoffs_ev: list[float] = []
        for value in wavefunction_cutoffs_ev:
            if type(value) is not float:
                raise TypeError("wavefunction_cutoffs_ev must contain built-in floats")
            typed_wavefunction_cutoffs_ev.append(value)
        if not isinstance(policy, Mapping):
            raise TypeError("policy must be a mapping")
        return cls(
            campaign_id=campaign_id,
            wavefunction_cutoffs_ev=tuple(typed_wavefunction_cutoffs_ev),
            policy=PwDftScfConvergencePolicy.from_dict(policy),
        )


@dataclass(frozen=True, slots=True)
class PwDftScfConvergenceGrid(PwDftScfCampaignPlan):
    """Declare a joint k-point and wavefunction-cutoff convergence grid."""

    campaign_id: str
    mesh_densities: tuple[int, ...]
    wavefunction_cutoffs_ev: tuple[float, ...]
    policy: PwDftScfConvergencePolicy

    def __post_init__(self) -> None:
        _validate_campaign_id(self.campaign_id)
        _validate_axis(self.mesh_densities, "mesh_densities")
        if any(type(value) is not int for value in self.mesh_densities):
            raise TypeError("mesh_densities must contain integers")
        _validate_axis(self.wavefunction_cutoffs_ev, "wavefunction_cutoffs_ev")
        if any(type(value) is not float for value in self.wavefunction_cutoffs_ev):
            raise TypeError("wavefunction_cutoffs_ev must contain floats")
        if type(self.policy) is not PwDftScfConvergencePolicy:
            raise TypeError("policy must be a PwDftScfConvergencePolicy")

    def bind(self, base_request: PwDftScfRequest) -> PwDftScfRecipe:
        return PwDftScfGridConvergenceRecipe(
            campaign_id=self.campaign_id,
            base_request=base_request,
            mesh_densities=self.mesh_densities,
            wavefunction_cutoffs_ev=self.wavefunction_cutoffs_ev,
            policy=self.policy,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "campaign_id": self.campaign_id,
            "kind": PwDftScfCampaignEnum.GRID.to_wire(),
            "mesh_densities": self.mesh_densities,
            "policy": self.policy.to_dict(),
            "wavefunction_cutoffs_ev": self.wavefunction_cutoffs_ev,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {
            "campaign_id",
            "kind",
            "mesh_densities",
            "policy",
            "wavefunction_cutoffs_ev",
        }:
            raise ValueError("convergence-grid fields do not match")
        campaign_id = values["campaign_id"]
        kind = values["kind"]
        mesh_densities = values["mesh_densities"]
        policy = values["policy"]
        wavefunction_cutoffs_ev = values["wavefunction_cutoffs_ev"]
        if type(campaign_id) is not str:
            raise TypeError("campaign_id must be a built-in string")
        if type(kind) is not str:
            raise TypeError("kind must be a built-in string")
        if PwDftScfCampaignEnum.from_wire(kind) is not PwDftScfCampaignEnum.GRID:
            raise ValueError("kind must identify a convergence grid")
        if not isinstance(mesh_densities, list):
            raise TypeError("mesh_densities must be a list")
        typed_mesh_densities: list[int] = []
        for value in mesh_densities:
            if type(value) is not int:
                raise TypeError("mesh_densities must contain built-in integers")
            typed_mesh_densities.append(value)
        if not isinstance(wavefunction_cutoffs_ev, list):
            raise TypeError("wavefunction_cutoffs_ev must be a list")
        typed_wavefunction_cutoffs_ev: list[float] = []
        for value in wavefunction_cutoffs_ev:
            if type(value) is not float:
                raise TypeError("wavefunction_cutoffs_ev must contain built-in floats")
            typed_wavefunction_cutoffs_ev.append(value)
        if not isinstance(policy, Mapping):
            raise TypeError("policy must be a mapping")
        return cls(
            campaign_id=campaign_id,
            mesh_densities=tuple(typed_mesh_densities),
            wavefunction_cutoffs_ev=tuple(typed_wavefunction_cutoffs_ev),
            policy=PwDftScfConvergencePolicy.from_dict(policy),
        )


PwDftScfCampaignKind: Mapping[
    PwDftScfCampaignEnum,
    type[PwDftScfCampaignPlan],
] = MappingProxyType(
    {
        PwDftScfCampaignEnum.SINGLE: PwDftScfSingleCalculation,
        PwDftScfCampaignEnum.KPOINT: PwDftScfKpointConvergence,
        PwDftScfCampaignEnum.ENCUT: PwDftScfEncutConvergence,
        PwDftScfCampaignEnum.GRID: PwDftScfConvergenceGrid,
    }
)


@dataclass(frozen=True, slots=True)
class PwDftScfRecipe(PwDftScfObject):
    """Base scientific recipe rooted in one calculator-neutral SCF request."""

    campaign_id: str
    base_request: PwDftScfRequest

    def __post_init__(self) -> None:
        _validate_campaign_id(self.campaign_id)
        if type(self.base_request) is not PwDftScfRequest:
            raise TypeError("base_request must be a PwDftScfRequest")

    def request_for(
        self,
        coordinate: PwDftScfConvergenceCoordinate,
        *,
        scope: str,
    ) -> PwDftScfRequest:
        """Project one coordinate into a uniquely identified immutable request."""
        mesh = coordinate.mesh_density
        cutoff = coordinate.wavefunction_cutoff_ev
        cutoff_label = f"{cutoff:g}".replace(".", "p")
        base_specification = self.base_request.specification
        derived_specification = replace(
            base_specification,
            # Every changed scientific coordinate receives distinct canonical
            # specification identity. Workflow scope affects occurrences only.
            simulation_id=(
                f"{base_specification.simulation_id}.Derived.k{mesh}.e{cutoff_label}"
            ),
            kpoint_sampling=replace(
                base_specification.kpoint_sampling,
                mesh=(mesh, mesh, mesh),
            ),
            wavefunction_cutoff_ev=cutoff,
        )
        return replace(
            self.base_request,
            evaluation_id=(
                f"{self.campaign_id}-{scope}-k{mesh}-e{cutoff_label}".lower()
            ),
            specification=derived_specification,
        )


@dataclass(frozen=True, slots=True)
class PwDftScfSingleCalculationRecipe(PwDftScfRecipe):
    """Declare one SCF calculation without parameter convergence."""


@dataclass(frozen=True, slots=True)
class PwDftScfKpointConvergenceRecipe(PwDftScfRecipe):
    """Vary cubic k-point density while holding cutoff energy fixed."""

    mesh_densities: tuple[int, ...]
    policy: PwDftScfConvergencePolicy

    def __post_init__(self) -> None:
        PwDftScfRecipe.__post_init__(self)
        _validate_axis(self.mesh_densities, "mesh_densities")
        if any(type(value) is not int for value in self.mesh_densities):
            raise TypeError("mesh_densities must contain integers")
        if type(self.policy) is not PwDftScfConvergencePolicy:
            raise TypeError("policy must be a PwDftScfConvergencePolicy")

    def coordinates(self) -> tuple[PwDftScfConvergenceCoordinate, ...]:
        """Return ordered initial k-point convergence coordinates."""
        cutoff = self.base_request.specification.wavefunction_cutoff_ev
        return tuple(
            PwDftScfConvergenceCoordinate(mesh, cutoff) for mesh in self.mesh_densities
        )


@dataclass(frozen=True, slots=True)
class PwDftScfEncutConvergenceRecipe(PwDftScfRecipe):
    """Vary cutoff energy while holding a cubic k-point mesh fixed."""

    wavefunction_cutoffs_ev: tuple[float, ...]
    policy: PwDftScfConvergencePolicy

    def __post_init__(self) -> None:
        PwDftScfRecipe.__post_init__(self)
        _validate_axis(self.wavefunction_cutoffs_ev, "wavefunction_cutoffs_ev")
        if any(type(value) is not float for value in self.wavefunction_cutoffs_ev):
            raise TypeError("wavefunction_cutoffs_ev must contain floats")
        if type(self.policy) is not PwDftScfConvergencePolicy:
            raise TypeError("policy must be a PwDftScfConvergencePolicy")
        _cubic_mesh_density(self.base_request.specification.kpoint_sampling.mesh)

    def coordinates(self) -> tuple[PwDftScfConvergenceCoordinate, ...]:
        """Return ordered initial cutoff convergence coordinates."""
        mesh = _cubic_mesh_density(self.base_request.specification.kpoint_sampling.mesh)
        return tuple(
            PwDftScfConvergenceCoordinate(mesh, cutoff)
            for cutoff in self.wavefunction_cutoffs_ev
        )


@dataclass(frozen=True, slots=True)
class PwDftScfGridConvergenceRecipe(PwDftScfRecipe):
    """Vary cubic k-point density and cutoff energy over a finite grid."""

    mesh_densities: tuple[int, ...]
    wavefunction_cutoffs_ev: tuple[float, ...]
    policy: PwDftScfConvergencePolicy

    def __post_init__(self) -> None:
        PwDftScfRecipe.__post_init__(self)
        _validate_axis(self.mesh_densities, "mesh_densities")
        if any(type(value) is not int for value in self.mesh_densities):
            raise TypeError("mesh_densities must contain integers")
        _validate_axis(self.wavefunction_cutoffs_ev, "wavefunction_cutoffs_ev")
        if any(type(value) is not float for value in self.wavefunction_cutoffs_ev):
            raise TypeError("wavefunction_cutoffs_ev must contain floats")
        if type(self.policy) is not PwDftScfConvergencePolicy:
            raise TypeError("policy must be a PwDftScfConvergencePolicy")

    def coordinates(self) -> tuple[PwDftScfConvergenceCoordinate, ...]:
        """Return the ordered Cartesian product of both initial axes."""
        return tuple(
            PwDftScfConvergenceCoordinate(mesh, cutoff)
            for mesh in self.mesh_densities
            for cutoff in self.wavefunction_cutoffs_ev
        )


def _validate_campaign_id(campaign_id: str) -> None:
    if type(campaign_id) is not str:
        raise TypeError("campaign_id must be a built-in string")
    if campaign_id == "":
        raise ValueError("campaign_id must be nonempty")


def _cubic_mesh_density(mesh: tuple[int, int, int]) -> int:
    if len(set(mesh)) != 1:
        raise ValueError("cutoff convergence requires a cubic k-point mesh")
    return mesh[0]


def _validate_axis(values: tuple[int | float, ...], label: str) -> None:
    if not values or tuple(sorted(set(values))) != values:
        raise ValueError(f"{label} must be nonempty, unique, and increasing")
    if any(float(value) <= 0.0 or not math.isfinite(float(value)) for value in values):
        raise ValueError(f"{label} must contain positive finite values")
