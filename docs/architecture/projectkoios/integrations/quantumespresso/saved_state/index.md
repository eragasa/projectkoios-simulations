# `integrations.quantumespresso.saved_state`

Immutable evidence declarations, closed JSON loading, and exact-file
verification for the selected subset of a Quantum ESPRESSO `prefix.save` tree:

- `QeSavedStateCalculation`
- `QeSavedStateArtifactRole`
- `QeSavedStateArtifact`
- `QeSavedStatePseudopotential`
- `QeSavedStateManifest`
- `QeSavedStateManifestJsonCodec`
- `QeSavedStateManifestVerifier`

The [proposed wavefunction and ultrasoft overlap requirements](wavefunction-metric-requirements.md)
separate file verification from coefficient decoding and physical metric
qualification. Neither additional capability is provided by the verifier.
