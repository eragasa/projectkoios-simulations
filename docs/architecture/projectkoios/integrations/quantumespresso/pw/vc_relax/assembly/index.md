# `vc_relax.assembly`

`QePwVcRelaxInputAssembler` is the public variable-cell `pw.x` input assembler.
It is initialized with a neutral relaxation specification, resolved structure,
and `QePwVcRelaxConfiguration`; its argument-free `assemble()` operation
returns the exact prepared calculator-input record.
