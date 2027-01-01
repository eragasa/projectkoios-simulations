# `quantumespresso.qexsd`

This package owns mechanically faithful parsing of explicit Quantum ESPRESSO
QEXSD bytes. `QexsdSource` binds exact bytes to an independently supplied
canonical path, SHA-256 digest, and byte count. The
`QuantumEspressoXsdDocumentParser` constructor requires that source; `execute()`
accepts the observed QEXSD `23.03.10` and `25.05.21` formats under the QES 1.0
namespace and returns an immutable `QexsdDocument`.

The parser preserves source order, native numeric values, declared unit labels,
structural relationships, and source-location labels. It performs no file
discovery, unit conversion, scientific-setting selection, calculation
acceptance, Kohn–Sham semantic construction, or calculator execution.

## Public owners

- `records.QexsdSource`
- `records.QexsdDocument`
- `spectral.QexsdBandLayout`, `spectral.QexsdBandChannel`, `spectral.QexsdBandLevel`
- `parsing.QuantumEspressoXsdDocumentParser`

Implementations remain in their defining modules and are not re-exported from
the integration package facade.

## Band layout

`document.band_layout` retains **output** `band_structure` fields. The parser
never substitutes input `nbnd`, row length, magnetization settings, weight sums
or electron count for a declaration. `document.band_count` is the total width
of one spatial row, not necessarily PW's input band count.

| `lsda` | `noncolin` | Output counts | Native blocks per spatial point |
|---|---|---|---|
| false | false | `nbnd` | paired scalar |
| true | false | `nbnd_up`, `nbnd_dw` | up, then down |
| false | true | `nbnd` | spinor, including without spin-orbit coupling |

An unflagged `nbnd`-only record remains readable as `unspecified` for the
reduced fixtures. Partial flags, incompatible flags, mixed dimensions and
incomplete pairs fail. Only XML whitespace (space, tab, CR and LF) may
surround spin flags and band counts; a nonbreaking space is not a separator.
Positive unequal channel counts are retained. Both
arrays must match the full row width at every point; occupations can also be
absent throughout. Declared sizes and spatial `nks` remain independent checks.

`document.native_levels(k_point_index=1)` labels the first spatial row in XML
order. The spatial and within-channel band indices are one-based. The channel
and band index identify a slot even when energies tie. Native k-point weights
are stored once per spatial point and never doubled or normalized. No weight
sum or channel population is imposed. See [PW extraction](../pw/data_extraction/index.md)
for the separate energy-ranked view.

The source basis for the block order and saved weights is QE 7.5
[`qexsd_init_band_structure`](https://github.com/QEF/q-e/blob/770a0b2d12928a67048e2f3da8d10d057e52179e/Modules/qexsd_init.f90#L1207-L1282)
and [`setup`](https://github.com/QEF/q-e/blob/770a0b2d12928a67048e2f3da8d10d057e52179e/PW/src/setup.f90#L654-L675).
This layout support is a Simulations extension, not a change to the historical
transfer inventory.

## Provenance and limits

The parser and direct tests were transferred from `ksdft2effmass` commit
`aa4098b3d32fe05436a1ba8dab18903a4347b20d`, root tree
`bf89bcd6132e4a5c66a41f26f47fe9ef961421da`. Exact donor paths and Git blob
identities are carried in the installed `provenance.json` resource.

The reduced fixtures verify bounded software behavior only. They do not exhaust
the upstream schemas, establish compatibility with every Quantum ESPRESSO
version, validate calculated material properties, or authorize calculator
execution.
