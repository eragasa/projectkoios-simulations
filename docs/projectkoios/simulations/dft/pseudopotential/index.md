# Plane-wave DFT pseudopotentials

This package owns exact plane-wave DFT pseudopotential declarations and local byte resolution.

- `model` defines [`DftPwPseudopotential`](DftPwPseudopotential/index.md) and `RelativisticTreatmentEnum`.
- `library` defines [`PseudopotentialLibrary`](library/PseudopotentialLibrary/index.md), which resolves one caller-selected exact identity to a verified machine-local path.

The declaration combines scientific parameterization metadata with exact filename, byte-size, SHA-256, and DFT-calculator identity. Provider integrations may specialize it with local deployment state. Collection membership, recommended cutoffs, input assembly, and scientific acceptance remain separate concerns.
