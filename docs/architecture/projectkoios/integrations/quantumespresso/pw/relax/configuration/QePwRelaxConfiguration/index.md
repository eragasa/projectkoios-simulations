# `QePwRelaxConfiguration`

`QePwRelaxConfiguration` is the immutable QE-native configuration consumed by
`QePwRelaxInputAssembler`. Its `ion_dynamics` field must be a `QeIonDynamics`
member. Shared `pw.x` controls are inherited from `QePwConfiguration`.
