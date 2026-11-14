"""Quantum ESPRESSO specialization of the plane-wave SCF workflow."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.serialization import SerializableValue
from projectkoios.simulations.workflows.pw_dft_scf.configuration import (
    PwDftScfWorkflowConfiguration,
)


@dataclass(frozen=True, slots=True)
class QePwScfWorkflowConfiguration(PwDftScfWorkflowConfiguration):
    """Identify one single-SCF workflow as a Quantum ESPRESSO workflow."""

    def __post_init__(self) -> None:
        PwDftScfWorkflowConfiguration.__post_init__(self)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "calculator": CalculatorIntegrationEnum.QUANTUM_ESPRESSO.to_wire(),
            "workflow": PwDftScfWorkflowConfiguration._mapping(self),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {"calculator", "workflow"}:
            raise ValueError("QE PW SCF workflow fields do not match")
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
        neutral = PwDftScfWorkflowConfiguration.from_dict(workflow)
        return cls(
            simulation=neutral.simulation,
            calculation=neutral.calculation,
            runtime=neutral.runtime,
            replay=neutral.replay,
            schema_version=neutral.schema_version,
        )


__all__ = ("QePwScfWorkflowConfiguration",)
