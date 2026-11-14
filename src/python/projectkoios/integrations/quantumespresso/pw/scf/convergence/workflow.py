"""Quantum ESPRESSO specialization of SCF convergence workflows."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.serialization import SerializableValue
from projectkoios.simulations.workflows.pw_dft_scf.convergence.workflow import (
    PwDftScfConvergenceWorkflow,
)


@dataclass(frozen=True, slots=True)
class QePwScfConvergenceWorkflow(PwDftScfConvergenceWorkflow):
    """Identify one SCF convergence campaign as a QE workflow."""

    def __post_init__(self) -> None:
        PwDftScfConvergenceWorkflow.__post_init__(self)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "calculator": CalculatorIntegrationEnum.QUANTUM_ESPRESSO.to_wire(),
            "workflow": PwDftScfConvergenceWorkflow._mapping(self),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {"calculator", "workflow"}:
            raise ValueError("QE SCF convergence workflow fields do not match")
        calculator = values["calculator"]
        workflow = values["workflow"]
        if type(calculator) is not str:
            raise TypeError("calculator must be a built-in string")
        if (
            CalculatorIntegrationEnum.from_wire(calculator)
            is not CalculatorIntegrationEnum.QUANTUM_ESPRESSO
        ):
            raise ValueError("calculator must identify Quantum ESPRESSO")
        if not isinstance(workflow, Mapping):
            raise TypeError("workflow must be a mapping")
        neutral = PwDftScfConvergenceWorkflow.from_dict(workflow)
        return cls(
            simulation=neutral.simulation,
            convergence=neutral.convergence,
            runtime=neutral.runtime,
            schema_version=neutral.schema_version,
        )


__all__ = ("QePwScfConvergenceWorkflow",)
