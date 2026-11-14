# QE relaxation input assembly and preparation

`assemble_relaxation_input_file` contains shared native-input composition used after the fixed-cell `QePwRelaxInputAssembler` or variable-cell `QePwVcRelaxInputAssembler` validates mode-specific policy. Each initialized public assembler has argument-free `assemble()` and returns `QePwInputFile`.

`QeIonicRelaxationOptions` binds the ionic optimizer, maximum ionic steps, and native energy and force tolerances. `QeLatticeVectorRelaxationOptions` separately binds the cell optimizer, allowed lattice degrees of freedom, target pressure, and pressure tolerance required by `vc-relax`.

`QePwRelaxationInputPreparer` is a downstream initialized action. It accepts an already assembled `QePwInputFile`, renders exact bytes, and creates `CalculatorInputRecord` with canonical specification identity and exact external pseudopotential requirements. It does not re-own scientific translation.

The neutral electronic convergence threshold is stored in eV. QE configuration carries `electronic_tolerance_ry`, rendered as `conv_thr`, and `electronic_atol_ry`, used only to qualify the eV-to-Ry comparison.

Fixed-cell `relax` forbids lattice-vector options and `&CELL`; `vc-relax` requires both and translates the declared cell-relaxation mode into explicit QE cell degrees of freedom. Both modes render `tstress = .true.`. The typed specification remains authoritative for `delta_n_electrons`, spin-polarized doublet intent, and pseudopotential identity; native assembly fails closed when supported QE controls cannot represent that intent. The resulting `CalculatorInputRecord` does not authorize `pw.x` execution or establish convergence or scientific acceptance.

## Documents

- [Implementation](implementation.md)
- [Schematics](schematics.md)
- [Numeric contract](numeric.md)
- [Scientific semantics](scientific.md)
