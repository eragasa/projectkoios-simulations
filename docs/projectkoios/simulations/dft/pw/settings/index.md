# Plane-wave DFT settings

Calculator-neutral plane-wave DFT settings contain scientific intent shared across providers. `PwDftKPointSamplingPolicy` owns regular-mesh and reduction intent. `AlignmentKind`, `PwDftTag`, `TagAlignment`, and `PW_DFT_TAG_ALIGNMENT_REGISTRY` document how shared scientific fields map to provider-native fields.

Calculation-mode vocabulary is not shared here. Quantum ESPRESSO owns `QePwCalculationEnum`; VASP owns `VaspCalculationEnum`. Neutral SCF and relaxation identity is carried by `PwDftScfSpecification` and `PwDftRelaxationSpecification`, rather than by provider wire strings.
