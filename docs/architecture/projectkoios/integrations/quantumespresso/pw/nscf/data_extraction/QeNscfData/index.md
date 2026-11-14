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
references, or spin semantics.

`QeNscfSpectralData.from_document(document)` retains the native fields of one
nominal `QexsdDocument` without reparsing. Construction of `QeNscfData` checks
all spectral fields against that supplied document, including ordered arrays,
unit labels, and source byte count. Reconstructing a result with substituted
spectra or metadata fails closed. This establishes internal source correlation,
not independent numerical verification or scientific validation.
