# `ControlBlock`

Immutable typed portion of the Quantum ESPRESSO `&CONTROL` namelist. Its required `calculation` field is an exact `QePwCalculationEnum`. Optional `prefix`, `pseudo_dir`, and `outdir` fields make run identity and resource locations explicit.

The block has no raw-line extension channel. In addition to calculation and calculator-local paths, it owns typed optional fields for the maximum ionic steps, total-energy and force convergence tolerances, and force/stress printing controls. `to_input_group()` renders those values into their exact QE names and boolean syntax.
