# `inputfile.assembly`

`QePwInputAssembler` is the public abstract base for calculation-specific
`pw.x` input assemblers. Assemblers are initialized objects and expose one
argument-free `assemble()` operation. They do not load configuration files,
select executables, execute calculators, or determine scientific acceptance.
