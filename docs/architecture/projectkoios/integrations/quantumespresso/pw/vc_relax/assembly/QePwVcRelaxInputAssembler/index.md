# `QePwVcRelaxInputAssembler`

`QePwVcRelaxInputAssembler` inherits from `QePwInputAssembler`. It accepts only
`ATOMIC_POSITIONS_AND_CELL` scope, verifies pressure and cell-mode controls, and
assembles `calculation='vc-relax'` with an explicit `&CELL` namelist.
