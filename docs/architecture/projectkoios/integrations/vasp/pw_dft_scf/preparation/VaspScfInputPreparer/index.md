# `VaspScfInputPreparer`

`configuration` holds explicit VASP-native policy. `prepare(request, structure)`
validates the calculator-neutral request and exact `StructureResolution`, then
assembles INCAR, KPOINTS, and POSCAR plus one exact external POTCAR requirement
in a `CalculatorInputRecord`.
