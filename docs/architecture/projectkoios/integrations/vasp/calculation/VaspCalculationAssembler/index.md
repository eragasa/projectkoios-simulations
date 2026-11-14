# `VaspCalculationAssembler`

Immutable initialized action containing one `VaspCalculationEnum`. Argument-free `assemble()` resolves the enum through `VASP_CALCULATION_DEFINITION_BY_ENUM`, constructs exact `IncarAssignment` values, and returns `VaspCalculationAssembly`.
