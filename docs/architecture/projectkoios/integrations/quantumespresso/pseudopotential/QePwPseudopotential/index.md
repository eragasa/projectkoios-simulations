# `QePwPseudopotential`

An immutable `DftPwPseudopotential` specialization for QE `pw.x`. It requires `calculator == CalculatorIntegrationEnum.QUANTUM_ESPRESSO`. Its optional `path` is deployment state and is deliberately absent from portable canonical serialization; `at_path()` returns a new value only after exact basename, size, and SHA-256 verification.
