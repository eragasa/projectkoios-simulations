# Comparing two synthetic ultrasoft observations

**Software verification only.** The importer prepares the candidate overlap
from build A factors. Separately, the reader checks a sealed pair of candidate
observations against two synthetic reference streams. A passing attempt means
that the supplied bytes meet the association checks and the [streaming
comparison](streaming-comparison.md) criteria. It does not identify a physical
metric, demonstrate independent execution or authorize a QE calculation.

## Calls and trust boundary

The public imports are `QeUltrasoftFactorImporter` from
`projectkoios.integrations.quantumespresso.ultrasoft.factor_import` and
`QeUltrasoftObservationReader` from
`projectkoios.integrations.quantumespresso.ultrasoft.observation_reader`.
All arguments are keyword-only. Both constructors take `plan`, `plan_sha256`,
`source` and `saved_points`. These are immutable bytes, the externally
supplied plan digest, synthetic source bytes and a tuple of two synthetic
point buffers, respectively. Do not derive the trust anchor from the received
plan. The constructors check identity and structure before consuming streams.

1. Give the importer **only** those inputs and call `execute(manifest=...,
   manifest_sha256=..., payloads=...)` with the isolated A factor manifest,
   its separate expected digest and its keyed payload stream. On success the
   returned tuple has two records in plan order with `saved_bands` and
   `overlap`. The [supplied-factor action](index.md) is available separately.
   Do not supply reference responses, response digests or the receipt to C.
2. The caller must freeze both points' candidate input, full and correction
   bytes and the four ordered site identities before releasing references.
   This package does not run, seal or isolate processes.
3. Construct the reader with the original inputs (not importer results), plus
   `receipt` and a separate `receipt_sha256`. Call `execute(seal=...,
   manifests=..., streams=...)`. The last two arguments are five-element
   tuples in `A-factors`, `B-factors`, `C-actions`, `A-actions`, `B-actions`
   order. Use fresh iterables for the reader, including A factors. No action
   is recomputed by the candidate during adjudication.

Each iterable yields `((plan_digest, part, ik, block, role), data)` with an
exact tuple key and one immutable byte buffer. Only built-in integers count
as indices. The caller supplies bounded buffers and owns external I/O,
including raising on a failed trailer **before** reporting exhaustion. The
reader validates metadata before reading any payload. It checks exact keys,
sizes and content digests in order, consumes both factor inventories and
checks the site seal before reading actions. It streams actions one block at
a time; it does not keep the full sweep. Equal bytes at distinct scheduled
keys are allowed. The five iterators must be distinct; an external adapter
must check the backing artifacts for aliases. No prefix is returned if an error surfaces
on the final exhaustion check.

The immutable result records `plan_sha256`, `receipt_sha256`,
`supervisor_sha256`, `seal_sha256`, the ordered `manifest_sha256` tuple and
both `points` with individual checks. Keep the original records separately
for key-level investigation. A point `fail` takes precedence over `unresolved`,
which takes precedence over `pass`. A finite but omitted correction is a
numerical discrepancy, not a malformed transport. Invalid structures,
associations or unsupported prerequisites raise instead of producing a
partial result. A missing sufficient positivity certificate stops import;
it is not a finding of indefiniteness. Source exceptions propagate.

## Synthetic bindings

The proposed `qe-uspp-observations/1` plan, five manifests and seal are
exercised with the following **synthetic substitutes**. The same closed
JSON rules apply to each metadata object: UTF-8 without BOM, at most 1 MiB,
eight container levels, unique declared keys, strings and nonnegative
signed-int64 integer tokens only. Digests are lowercase SHA-256 of exact
bytes, including whitespace. The first point is zero and the second nonzero,
with distinct positive signed-int32 `ik`, 21–2,048 rows and 20 bands each.

- `source` hashes a record with `profile: synthetic-uspp-source/1`, `types`
  (two one-based species indices in source-atom order, contiguous from 1),
  `radial` (a list of angular momenta per species) and `points` (two ordered
  records with `ik` and `indices`). Each `indices` hashes the concatenation
  `mill || igk || global`. Both index vectors must be positive and injective.
  This commits a selected row trace, not an actual QE reciprocal inventory.
- `wavefunction` hashes the synthetic point buffer: $n$ ordered signed int64
  Miller triples followed by 20 columns of $n$ complex128 coefficients,
  $344n$ bytes in all. The column bytes must match the first probe identity.
  Real and imaginary binary64 components occur in that order. All scalar
  encodings are little-endian. These are not files for the [QE decoder](../wavefunction/index.md).
- `coordinates` hashes `xk || bg || tau || alat || omega` (160 bytes).
  Cell and site bytes must agree across points. Require positive length and
  volume, finite entries and a noninteger site contrast in turns at the
  second point for at least one row. For **exact invented numbers** evaluate
  $(\mathrm{xk}+\mathrm{bg}\,m)\cdot(\mathrm{tau}_1-\mathrm{tau}_2)$
  as a rational number. There is no native unit conversion, uncertainty
  inference or rounding to an ideal point.
- The receipt has `profile: synthetic-uspp-receipt/1`, `plan`, `attempt`,
  `supervisor`, `seal`, one digest field named for each of the five parts,
  and positive event ordinals `sealed < released`. This checks recorded
  order, not whether disclosure actually occurred as recorded.

Both paths check the three channel declarations against radial ordinals
and real-harmonic slots, require species-major offsets and return factors in
source-atom order. The importer joins Miller labels and checks increasing
global indices after the join. The reader derives the permutation by ranking
globals, checks saved labels and decodes coefficients and factors from scalar
pairs. It independently counts preceding projector columns, checks A/B
agreement and reconstructs both site digests in saved order. The common wire
and trace validators are shared software, not two independent attestations.

The 24/33-row controls use a non-self-inverse row permutation and reversed
species order. The independent analytic action has paired correction squares
2 and 8. Tests also route actual synthetic candidate results from the importer
through the reader, and separately exercise late failures and wrong finite
corrections after rebuilding synthetic identities.

External occurrence, saved-manifest, build, normalization, quota and budget
identities remain opaque references. The [native preflight](../saved_state/ultrasoft-reference-preflight.md)
remains open: neither these substitutes nor the proposed [reference driver](reference-driver.md)
provide a trusted supervisor, file adapter, native source verification,
physical normalization, approved thresholds or historical-transfer bounds.
