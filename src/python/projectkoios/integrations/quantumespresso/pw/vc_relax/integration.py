"""Quantum ESPRESSO variable-cell relaxation integration."""

from __future__ import annotations

from dataclasses import dataclass, replace

from projectkoios.integrations.quantumespresso.pw.relaxation.assembly import (
    QePwRelaxationInputPreparer,
)
from projectkoios.integrations.quantumespresso.pw.vc_relax.assembly import (
    QePwVcRelaxInputAssembler,
)
from projectkoios.integrations.quantumespresso.pw.vc_relax.configuration import (
    QePwVcRelaxConfiguration,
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
class QePwVcRelaxIntegration(PwDftRelaxationIntegration):
    """Implement the calculator-neutral variable-cell relaxation contract."""

    configuration: QePwVcRelaxConfiguration

    def __post_init__(self) -> None:
        if type(self.configuration) is not QePwVcRelaxConfiguration:
            raise TypeError("configuration must be a QePwVcRelaxConfiguration")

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
            supported_scopes=(PwDftRelaxationScope.ATOMIC_POSITIONS_AND_CELL,),
        )

    def prepare(
        self,
        request: PwDftRelaxationRequest,
        structure: StructureResolution,
    ) -> CalculatorInputRecord:
        """Return exact prepared variable-cell QE input."""
        assembler = QePwVcRelaxInputAssembler(
            specification=request.specification,
            structure=structure,
            configuration=self.configuration,
        )
        input_file = assembler.assemble()
        return QePwRelaxationInputPreparer(
            specification=request.specification,
            input_file=input_file,
            configuration=self.configuration,
            lattice_vector_options=assembler.lattice_vector_options,
        ).prepare()
