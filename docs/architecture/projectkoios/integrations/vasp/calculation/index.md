# VASP calculation assembly

`VaspCalculationEnum` is the provider-owned calculation vocabulary. `VASP_CALCULATION_DEFINITION_BY_ENUM` is the immutable enum-to-`VaspCalculationDefinition` mapping containing exact INCAR assignments, alignment classification, unresolved input requirements, and qualification text.

`VaspCalculationAssembler` is initialized with one `VaspCalculationEnum`. Its argument-free `assemble()` returns `VaspCalculationAssembly`; no empty action object or calculator-neutral calculation enum is used.
