# One full-complex PWSCF wavefunction point

`projectkoios.integrations.quantumespresso.wavefunction.QeWavefunctionDecoder`
reads a single NSCF point from an explicitly identified saved state. The
implementation is tested on synthetic records only. It neither launches a
calculator nor constructs the ultrasoft overlap. In particular, its coefficient
matrix is **not** a certificate of Euclidean orthonormality or of a common
band gauge with another artifact.

## Caller contract

Supply the root containing `prefix.save`, the exact manifest bytes and an
independently trusted lowercase SHA-256. The point number is a positive
one-based built-in integer fitting signed int32. Supply an explicit
`ScalarQuantity` with a nonnegative finite binary64 magnitude and canonical
`PhysicalUnit("1/bohr")`. No implicit conversion, bare number or default
tolerance is accepted. The caller must justify the component bound separately.

```python
from projectkoios.integrations.quantumespresso.wavefunction import QeWavefunctionDecoder
from projectkoios.physkit.units import PhysicalUnit, ScalarQuantity

point = QeWavefunctionDecoder(
    source_root=source_root,
    manifest_bytes=manifest_bytes,
    manifest_sha256=trusted_digest,
    point_index=point_index,
    coordinate_tolerance=ScalarQuantity(
        magnitude=absolute_bound_inverse_bohr, unit=PhysicalUnit("1/bohr")
    ),
).execute()
```

The [saved-state verifier](../saved_state/index.md) checks all selected artifacts,
including the UPFs. The decoder rechecks the bytes consumed from
`data-file-schema.xml` and `wfcN.dat` and uses the [QEXSD parser](../qexsd/index.md)
without changing its record. Additional checks on the same XML bytes require
PWSCF 7.5, QEXSD `25.05.21`, Hartree atomic units, NSCF input, successful exit,
matching species and filenames, explicit false band-structure spin flags and
one positive `npw` per point. The decoder does not infer file identity from
energies or select a nearby point.

## Representation and checks

- The supported ABI uses little-endian Fortran sequential records with positive
  paired four-byte lengths, int32 fields, binary64 reals and interleaved real
  and imaginary components. Require `ispin=1`, `gamma_only=0`, `scalef=1` and
  `npol=1`. A full-complex file at zero wavevector is allowed.
- `point.miller_indices` is an immutable `Int64Array` of shape `(igwx, 3)`.
  `igwx` must match the XML `npw`. Preserve `ngw` independently. Neither
  Miller triples nor bands are reordered. Each column of `point.coefficients`
  is one complete file band, represented by a `ComplexMatrixQuantity` of
  shape `(igwx, nbnd)`, dtype complex128 and `Unitless()` unit.
- `wavevector` and `reciprocal_vectors` are PhysKit `VectorQuantity` and
  `MatrixQuantity` values in inverse bohr. The latter stores **columns**
  $B=[b_1\ b_2\ b_3]$ so row $m$ denotes $k+Bm$. `document` retains the
  unscaled XML values in their original order. `reciprocal_scale` is
  $2\pi/\mathrm{alat}$ in inverse bohr. `wavevector_residual` and
  `reciprocal_residuals` store binary minus scaled XML. Every absolute
  component must be at most `coordinate_tolerance`. Do not snap or normalize.
- The manifest, XML and wavefunction limits are 4, 8 and 18 MiB respectively,
  in addition to the verifier's limits. At most 65,536 rows, 4,096 bands and
  1,048,576 complex coefficients are allowed. Check the total byte length
  and each record boundary. Reject nonfinite data, zero columns, repeated
  Miller triples, arithmetic overflow and inconsistent associations. No partial
  result is returned.

The direct `projectkoios-optimization[numpy]` requirement matches the revision
already required by the pinned PhysKit. Optimization owns numerical typing,
scalar validation and immutable integer storage; PhysKit owns unit-bearing and
explicitly unitless quantities. The decoder owns the file layout and correlation.

The 312-byte synthetic fixture checks exact signed triples, complex entries,
axis order and point association with `ngw != igwx`. It is not an independently
decoded native reference. Comparison to such a reference, qualification of any
physical metric action, and consumer scientific acceptance remain separate.
