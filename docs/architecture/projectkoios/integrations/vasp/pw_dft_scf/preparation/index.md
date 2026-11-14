# VASP SCF calculator-input preparation

`CalculatorIntegrationEnum.VASP` selects this integration.
`VaspScfInputPreparer(configuration=...)` translates a calculator-neutral
`PwDftScfRequest` and exact `StructureResolution` into INCAR, KPOINTS, POSCAR,
and one exact external POTCAR requirement. It returns a content-addressed
`CalculatorInputRecord` correlated to the canonical simulation specification.

## Current POTCAR boundary

The maintained translator accepts exactly one VASP pseudopotential and emits one
external requirement named `POTCAR`. The caller may supply that exact licensed
artifact locally; the repository does not retain or distribute its bytes.
Multi-species POTCAR ordering and concatenation are not implemented and are
rejected rather than inferred.

## Defect extension status

The translator derives `ISPIN`, `NUPDOWN`, and `MAGMOM` from neutral spin intent
and derives charged `NELECT` from the neutral valence electron count established
by exact pseudopotential metadata plus `delta_n_electrons`. Neutral Si:P requires a spin-polarized doublet with
`delta_n_electrons == 0`; its odd neutral electron count arises from the P
pseudopotential rather than a charged-cell electron.

A VASP relaxation input translator with the same charge, spin, cell-mode, and
exact-input behavior is still required before complete VASP relaxation support.
Preparation does not authorize execution.

## Documents

- [`VaspScfInputPreparer`](VaspScfInputPreparer/)
