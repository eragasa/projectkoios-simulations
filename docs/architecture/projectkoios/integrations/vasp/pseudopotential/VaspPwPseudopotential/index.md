# `VaspPwPseudopotential`

An immutable `DftPwPseudopotential` specialization for VASP. It requires `calculator == CalculatorIntegrationEnum.VASP`. Its optional `path` is deployment state and is deliberately absent from portable canonical serialization; `at_path()` returns a new value only after exact basename, size, and SHA-256 verification.

The value identifies one exact local POTCAR artifact without retaining or distributing its licensed bytes. Current VASP SCF translation supports a single-species POTCAR only. Multi-species component ordering and concatenation remain unsupported rather than being inferred from filenames.
