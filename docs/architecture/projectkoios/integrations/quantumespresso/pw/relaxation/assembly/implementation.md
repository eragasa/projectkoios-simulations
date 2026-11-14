# QE relaxation input assembly implementation

## Native assembly boundary

`QePwRelaxInputAssembler` and `QePwVcRelaxInputAssembler` are outward provider actions initialized with a `PwDftRelaxationSpecification`, matching `StructureResolution`, and mode-specific QE configuration. Their argument-free `assemble()` methods return `QePwInputFile`.

The shared `assemble_relaxation_input_file` behavior creates `ResolvedPwDftSimulation` before provider translation so exact structure, composition, charge, spin, and pseudopotential relationships are validated. It consumes the explicit `QePwCalculationEnum` and optional lattice-vector controls; fixed-cell `RELAX` rejects cell controls, while `VC_RELAX` requires them.

## Validation and native input

Assembly rejects mismatched species, non-QE pseudopotentials, mismatched pseudopotential filenames, unsupported spin and site moments, and non-fixed occupation. Disabled spatial and time-reversal reductions map independently to QE `nosym` and `noinv`. The neutral electronic threshold is converted from eV to Ry and must agree with `electronic_tolerance_ry` within `electronic_atol_ry`.

After qualification, the native input carries `conv_thr`, `electron_maxstep`, explicit fixed occupations, converted cutoff and ionic stopping controls, and typed calculation identity. Variable-cell assembly additionally carries explicit cell dynamics, degrees of freedom, target pressure, and pressure tolerance. Both modes request stress output.

## Preparation boundary

`QePwRelaxationInputPreparer` is initialized with the exact specification, assembled `QePwInputFile`, QE configuration, and applicable lattice-vector options. Its argument-free `prepare()` renders the native file and returns `CalculatorInputRecord` containing exact artifact bytes, canonical source identity, and exact pseudopotential requirements.

The prepared-input record does not duplicate translation behavior as generic string-keyed metadata. Typed specifications, initialized assemblers, and provider-native input objects own that behavior. Filesystem staging, calculator execution, output normalization, evidence production, and scientific acceptance remain separate operations.
