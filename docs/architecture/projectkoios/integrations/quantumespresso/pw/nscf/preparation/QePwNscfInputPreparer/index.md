# `QePwNscfInputPreparer`

`configuration` supplies explicit QE-native NSCF policy.
`prepare(structure)` validates an exact `StructureResolution` and assembles one
input with explicit `nbnd`, fixed occupations, disabled symmetry and inversion
reduction, and source-ordered `K_POINTS crystal` values.
