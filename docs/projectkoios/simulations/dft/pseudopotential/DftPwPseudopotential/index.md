# `DftPwPseudopotential`

An immutable plane-wave DFT pseudopotential parameterization bound to exact artifact identity. Public fields identify the element, exchange-correlation compatibility, formalism, relativistic treatment, valence-electron count, target DFT calculator, basename, byte size, and SHA-256. `verify_path()` authenticates a local path whose basename matches and whose strict target is a regular file with the declared byte size and SHA-256. A valid symbolic link is therefore permitted; deployment state remains outside the portable record.
