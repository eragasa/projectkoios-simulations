# Quantum ESPRESSO pseudopotentials

`QePwPseudopotential` specializes `DftPwPseudopotential` for Quantum ESPRESSO `pw.x`. It retains the same portable parameterization and exact artifact identity while adding one optional, machine-local `path`. A non-null path is verified against the declared basename, byte size, and SHA-256. UPF is a fixed QE boundary representation, not a configurable enum or version field.
