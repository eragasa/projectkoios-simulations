# `QePwInputFileAssembler`

Initialized immutable action for composing one `QePwInputFile` from an exact `UnitCell`, typed `QePwCalculationEnum`, caller-supplied namelists/cards, explicit structure-card units, numeric precision, and card order. Optional `prefix`, `pseudo_dir`, `outdir`, or a matching typed `ControlBlock` are constructor state.

Initialization validates the unit cell, exact group types and unique group names, supported structure-card units, positive coordinate precision, supported unique card-order names, and consistency with an optional typed control block. It also rejects caller-supplied duplicates of the generated structure cards. Argument-free `assemble()` emits `ATOMIC_POSITIONS` and `CELL_PARAMETERS` from the retained unit cell, orders namelists before cards, and returns the native input object. It does not render bytes, stage files, prepare a `CalculatorInputRecord`, or execute Quantum ESPRESSO.
