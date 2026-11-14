# `relax.assembly`

`QePwRelaxInputAssembler` is the public fixed-cell `pw.x` input assembler. It
is initialized with a neutral relaxation specification, resolved structure,
and `QePwRelaxConfiguration`; its argument-free `assemble()` operation returns
the exact prepared calculator-input record.
