# `QePwToWannier90PreparedInputs`

This immutable value binds:

- the native `QePwToWannier90InputFile`;
- `prefix`, `outdir`, and `seedname`;
- the exact `.nnkp` basename, SHA-256 digest, and byte size;
- the parent NSCF saved-state manifest SHA-256 digest; and
- the required `.amn`, `.mmn`, and `.eig` output basenames.

Input, dependency, and output basenames must be safe and collision-free.
