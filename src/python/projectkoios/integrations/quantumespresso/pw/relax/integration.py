"""Quantum ESPRESSO fixed-cell relaxation integration."""

from __future__ import annotations

from dataclasses import dataclass, replace

from projectkoios.integrations.quantumespresso.pw.relax.assembly import (
    QePwRelaxInputAssembler,
)
from projectkoios.integrations.quantumespresso.pw.relax.configuration import (
    QePwRelaxConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.relaxation.assembly import (
    QePwRelaxationInputPreparer,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import CalculatorInputRecord
from projectkoios.simulations.dft.pw.relaxation.base import PwDftRelaxationScope
from projectkoios.simulations.dft.pw.relaxation.capabilities import (
    PW_DFT_RELAXATION_INTEGRATION_DESCRIPTIONS,
    PwDftRelaxationIntegrationDescription,
)
from projectkoios.simulations.dft.pw.relaxation.integration import (
    PwDftRelaxationIntegration,
)
from projectkoios.simulations.dft.pw.relaxation.request import PwDftRelaxationRequest
from projectkoios.simulations.structure import StructureResolution


@dataclass(frozen=True, slots=True)
class QePwRelaxIntegration(PwDftRelaxationIntegration):
    """Implement the calculator-neutral fixed-cell relaxation contract."""

    configuration: QePwRelaxConfiguration

    def __post_init__(self) -> None:
        if type(self.configuration) is not QePwRelaxConfiguration:
            raise TypeError("configuration must be a QePwRelaxConfiguration")

    @property
    def description(self) -> PwDftRelaxationIntegrationDescription:
        """Return the reviewed QE integration description."""
        matches = tuple(
            item
            for item in PW_DFT_RELAXATION_INTEGRATION_DESCRIPTIONS
            if item.integration_id is CalculatorIntegrationEnum.QUANTUM_ESPRESSO
        )
        if len(matches) != 1:
            raise RuntimeError("QE relaxation integration description is not unique")
        return replace(
            matches[0],
            supported_scopes=(PwDftRelaxationScope.ATOMIC_POSITIONS,),
        )

    def prepare(
        self,
        request: PwDftRelaxationRequest,
        structure: StructureResolution,
    ) -> CalculatorInputRecord:
        """Return exact prepared fixed-cell QE input."""
        assembler = QePwRelaxInputAssembler(
            specification=request.specification,
            structure=structure,
            configuration=self.configuration,
        )
        input_file = assembler.assemble()
        return QePwRelaxationInputPreparer(
            specification=request.specification,
            input_file=input_file,
            configuration=self.configuration,
            lattice_vector_options=None,
        ).prepare()
