# Shared `pw.x` data sources

`QePwDataSources` composes parsed captured streams, optional parsed QEXSD data,
optional execution evidence, and an optional exact execution-artifact identity.
It is shared by the SCF, NSCF, `relax`, and `vc-relax` facades.

Composition keeps stdout, stderr, QEXSD, execution records, and artifact
identities distinct. Construction validates execution/stream filename pairing
but does not merge observations or decide scientific acceptance. Mode facades
add mode-specific normalized data and mechanical consistency observations while
retaining compatibility properties for the previous flattened access paths.

## Spectral views

`QexsdData.energy_ordered_levels(k_point_index=1)` returns levels at one
one-based spatial point. It requires explicit spin flags and nondecreasing
energies within each native block. For LSDA only, it merges the two blocks by
energy with ties in XML order. Occupation (or `None`), channel, spatial index
and within-channel band index travel with each energy. The parser itself
preserves even unordered rows; the ordered view rejects an inverted block.

Index **r − 1** in this tuple selects one-based rank **r**, not native slot r.
Scalar levels are not duplicated. Calling code owns the choice of ranks and
whether a common ranking is physically appropriate; this API does not infer
spin populations, chemical potentials, filling, band connectivity or a gap.

`QePlaneWaveFrameExtractor` checks channel count and, when declared, spinor
components against the layout. The frame uses the common per-channel band
count, rejecting unequal widths. These metadata checks do not establish
wavefunction decoding support for additional spin layouts.
