# `QeNscfData`

Unified immutable NSCF facade containing a composed `QePwDataSources` record
with:

- parsed stdout and stderr with exact artifact identities;
- the supplied parsed QEXSD document and interpreted final structure;
- `QeNscfSpectralData` with source-ordered k-points, weights, eigenvalues, and
  optional occupations;
- mechanical terminal and declared-shape consistency observations; and
- an optional typed calculator execution record.

Properties expose the spectral and QEXSD identity fields. Values remain native:
extraction does not silently normalize units, coordinates, weights, energy
references, or spin semantics. `band_layout` preserves the output declarations.
`band_count` is the total native row width, whereas `expected_band_count` is
PW's input `nbnd` and must match **each** channel. A 3+3 LSDA row therefore
has width six but requires a declaration of three. Unequal widths can be
retained in `QeNscfSpectralData` but cannot satisfy a single declared width.
Both extraction and direct `QeNscfData` construction reject these layouts,
even if the native arrays and their source identities agree.
Use the [shared QEXSD view](../../../data_extraction/index.md) for energy ranks.

`QeNscfSpectralData.from_document(document)` retains the native fields of one
nominal `QexsdDocument` without reparsing. Construction of `QeNscfData` checks
all spectral fields against that supplied document, including ordered arrays,
unit labels, and source byte count. Reconstructing a result with substituted
spectra or metadata fails closed. This establishes internal source correlation,
not independent numerical verification or scientific validation.
