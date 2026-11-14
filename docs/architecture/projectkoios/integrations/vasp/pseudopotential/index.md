# VASP plane-wave pseudopotentials

`VaspPwPseudopotential` specializes `DftPwPseudopotential` for VASP. It retains the same portable scientific parameterization and exact artifact identity while adding one optional machine-local `path`. A non-null path is verified against the declared basename, byte size, and SHA-256. No complete POTCAR installation or repository-managed library is required; current SCF translation accepts one exact operator-supplied single-species artifact.

See [`VaspPwPseudopotential`](VaspPwPseudopotential/index.md).
