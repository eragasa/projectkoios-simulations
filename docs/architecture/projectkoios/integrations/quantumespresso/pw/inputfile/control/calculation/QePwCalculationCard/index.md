# `QePwCalculationCard`

Immutable slotted `QeControlCard` specialization with a typed `calculation: QePwCalculationEnum` field. Construction derives the exact lexical assignment through `calculation.to_wire()` and defaults to `QePwCalculationEnum.SCF`.
