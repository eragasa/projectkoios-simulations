# `QePwCalculationEnum`

Provider-owned Quantum ESPRESSO `pw.x` calculation vocabulary. Members are `SCF`, `NSCF`, `BANDS`, `RELAX`, `MD`, `VC_RELAX`, and `VC_MD`; `to_wire()` returns the exact QE lexical values `scf`, `nscf`, `bands`, `relax`, `md`, `vc-relax`, and `vc-md`.

Calculator-neutral specifications do not import this enum. QE assemblers select it while translating neutral SCF or relaxation intent into native `QePwInputFile` objects.
