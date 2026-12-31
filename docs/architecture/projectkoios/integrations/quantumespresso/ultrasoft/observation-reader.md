# Contract for reading ultrasoft reference observations

**Proposed wire profile `qe-uspp-observations/1`; synthetic controls only.**
No reader, driver or evidence store is implemented by this document. The
[preflight](../saved_state/ultrasoft-reference-preflight.md) still stops
before native access, build, run or export. This profile specifies what a
future Simulations reader must verify before it can supply one complete
comparison. The [factor import](factor-import.md) is a separate operation.
Neither belongs in a calculator-neutral model, a workflow or a consumer.

## Who may see what, and when?

The [driver design](reference-driver.md) distinguishes unchanged build A,
instrumented build B and candidate C. Keep their observations separate.
The reader accepts immutable inputs from a caller with a trusted record of
an attempt. The observer cannot provide its own trust anchor. Matching a
SHA-256 printed beside a payload is not authentication of its origin.

1. **Freeze.** Before any observation, fix the exact plan bytes and their
   independently retained digest. Bind one unique attempt to one occurrence,
   one saved-state manifest and two ordered point selections. A retry has a
   different attempt and plan digest. No field authorizes execution.
2. **Isolate.** The proposed supervisor records two normal exits, staged and
   retained input checks before and after use, actual opens (including UPFs),
   build identities, branch and probe traces, output inventories and failure
   records. Store the two reference response streams outside C's view. Give C
   the plan, its verified saved inputs and **only A's factor manifest and
   factor payloads**, with the expected factor-manifest digest supplied
   independently. Do not expose even reference response digests to C.
3. **Seal.** C independently constructs all probes and recomputes both
   responses with the [supplied action](index.md). Seal its complete manifest
   and payloads for **both points** before releasing any reference response
   to adjudication. A positivity stop, interruption or missing observation
   ends the attempt. No regenerated candidate after release.
4. **Adjudicate.** An independent reader obtains the plan, the five manifest
   digests below, the supervisor record identity and the seal-before-release
   record from the trusted caller. Check the same A factor identity was given
   to C. Verify the records against the plan and each other. Do not infer
   separation, timing or build independence from a filename, timestamp,
   successful checksum, Python object identity or self-reported flag.

A future native attempt requires a separately approved mechanism for these
trust and access boundaries. Without it, report unavailable provenance, not
a successful authenticated read. Synthetic tests use independent in-memory
expected records and deliberately distinguish fixtures from native evidence.

## Closed metadata

The following names define the complete proposed transport objects. Bind
**exact bytes**, not normalized or reserialized JSON. Use UTF-8 without BOM,
one object, no duplicate keys at any depth, no unknown or missing fields,
no nulls, booleans, floats, nonfinite constants or trailing data. Use only
nonnegative JSON integer tokens without sign, exponent or leading zeros for
counts, ordinals and identifiers; require signed-int64 range, never numeric
strings. Digests are 64 lowercase hexadecimal characters. Bound nesting to
8 containers and each plan, seal or manifest to 1 MiB before parsing. Validate
sizes, counts and the plan-derived inventory before allocating arrays.

- **Plan:** `profile`, `attempt`, `occurrence`, `saved_manifest`, `source`,
  `build_a`, `build_b`, `candidate`, `reader`, `normalization`, `budgets`,
  `resources`, `points`. `profile` is the literal above. Except `points`,
  all remaining values are digests of independently identified records.
  Bind the occurrence, original producer and input identities, actual cell,
  species, sites, UPFs, density, XML, storage profile, grids and settings in
  `occurrence` and `source`; bind the exact existing saved manifest bytes
  in `saved_manifest`. Build records include source, submodules, patches,
  flags, binary, linkage and runtime. Candidate and reader records identify
  their distinct implementations. Require the reviewed normalization trace,
  coordinate uncertainty, arithmetic rules and quotas, not merely their
  digest syntax. These external records need separate review; no opaque
  digest by itself supplies the missing evidence.
- **Points:** exactly two objects in order, each with `ik`, `kind`, `rows`,
  `wavefunction`, `coordinates`, `probes`. Use distinct positive signed-int32
  global `ik` values, `kind` first `zero` then `nonzero`, and $21\le n\le2048$
  for `rows`. `wavefunction` identifies the saved artifact bytes;
  `coordinates` identifies the point and precision record; `probes` lists
  the exact saved-order input digests in the schedule below. `kind` is an
  assertion to verify, never a rule for adjusting a coordinate.
- **Manifest:** `profile`, `plan`, `attempt`, `part`, `producer`, `parents`,
  `entries`. `plan` hashes the entire plan; `attempt` matches the plan;
  `part` selects one row below. `producer` equals that plan record's digest.
  `parents` is the ordered list of exact manifest digests shown, not names.
  There is exactly one manifest of each part per attempt. Factor records
  cannot point forward to responses. C cannot depend on B or on a reference
  response. The external receipt binds all five digests to their parts.

| `part` | Producer field | Parent parts in order | Entries per point |
|---|---|---|---|
| `A-factors` | `build_a` | none | 15 factor roles |
| `B-factors` | `build_b` | none | 15 factor roles |
| `C-actions` | `candidate` | `A-factors` | `input`, `full`, `correction` per block |
| `A-actions` | `build_a` | `A-factors` | `input`, `full` per block |
| `B-actions` | `build_b` | `B-factors` | `input`, `full`, `correction` per block |

The **candidate seal** is a separate metadata object with `profile`, `plan`,
`attempt`, `candidate`, `a_factors`, `c_actions`, `sites`. The first four
values must agree with the plan and its digest. The next two are the exact
manifest digests for `A-factors` and `C-actions`. `sites` lists exactly four
objects in point-list then source-atom order, each with `ik`, `atom` (1 or
2), `projectors` and `augmentation` (the two ordered digests defined by the
factor import). The external supervisor binds the exact seal digest before
release; this object does not attest to its own creation time. It adds no
sixth payload stream.

Each manifest entry has exactly `ik`, `block`, `role`, `byte_count`, `sha256`.
The external key is `(plan digest, part, ik, block, role)`. Use point-list
order, then increasing block ordinal, then the declared role order; block
zero is reserved for the [factor roles and layouts](factor-import.md).
A key occurs exactly once. Equal payload digests are allowed, but do not
collapse distinct keys. Each part's `entries` is an array; the planned
counts and role sequence are mandatory even for a one-column block. The
version, part, plan, point, block and role fix shape, ordered axes, units,
scalar representation and traversal; there are no caller-selectable dtype,
permutation, path or padding overrides.

Use a bounded read of exactly the declared count followed by an end check.
Verify the digest of those same bytes before conversion. Reject missing,
aliased or undeclared artifacts, links, changes on reread and incomplete
inventories. A future file adapter must pin a private regular-file source
and verify every reopen; no discovery or fallback. Keep one bounded tile
per stream, not a cache of all coordinates. A stream must close successfully
and prove exhaustion even after its last expected entry. Retain failures;
never splice attempts or return a passing prefix.

## Independent point and response checks

Independently verify the saved-state manifest, XML, binary and UPF identities.
Read the [saved records](../saved_state/wavefunction-metric-requirements.md)
without using the candidate decoder's parsed arrays, record offsets or row
map. Check every marker, exact length, nonzero band, point suffix, binary
`ik`, XML sequence position, flags and coordinate conversions. Require
`igwx = npw = ngk(ik) = n`, 20 bands, scalar full-complex storage and the
restricted driver profile. Preserve `ngw` independently; `npwx` is only a
workspace stride. Keep original signed component bytes and ordered triples.
Compare A and B's independently read native maps and factors as specified
in the import contract. Neither array shape nor agreement of actions can
replace this step.

For $h=\lceil n/16\rceil$, enforce $h+5$ calls and $n+44$ columns per
point per path. In saved order, the exact inputs are:

| One-based block | Columns | Width |
|---|---|---:|
| 1 | unmodified saved frame, including phases | 20 |
| 2 | $e_1$ | 1 |
| 3 | $e_1+i e_n$, $e_2-i e_{n-1}$ | 2 |
| 4 | $e_1$ again | 1 |
| $5+j$, $0\le j<h$ | coordinates starting at $1+16j$ | $\min(16,n-16j)$ |
| $5+h$ | $i\psi_2,-i\psi_1,\psi_3,\ldots,\psi_{20}$ | 20 |

Start coordinates and the pair at positive zero in both components. Apply
phases by exact component swaps and sign flips, including zero. Check each
constructed saved-order digest against `probes`. For each role require
exactly $16nm$ bytes for width $m$: dimensionless complex `(row,column)`,
first index fastest, little-endian binary64 real then imaginary, no markers,
nonfinite values, padding or extra bytes. A and B use native order, C uses
saved order. Check A/B inputs against the independently permuted probes;
block 1 must be the actual loaded bands, not an expected frame substituted
by the exporter. Check C inputs independently. Require A/B input and full
bytes to agree and blocks 2 and 4 to repeat bitwise within each path for
all its roles. The occurrence of $e_1$ in the wider sweep tile is not a width-one repeat.

The independent reader constructs `QeUltrasoftProbeObservations` with A's
original input/full, B's instrumented input/full/direct correction and C's
sealed response. Never infer B's correction as `full - input`. Supply the
independently decoded saved frame to the [streaming comparator](streaming-comparison.md).
Its checks are additional to transport verification. Distinguish malformed
or unsupported input, failed identity, unresolved prerequisites and a
numerical failure. A numerical point result is provisional until **both**
points, all streams and the supervisor record have closed. Report attempts,
keys, hashes, failures, uncertainty and worst checks per role separately.
Do not treat omitted checks as passes or infer a physical metric from this
software exercise.

## Sizing and synthetic acceptance

The [driver subtotal](reference-driver.md) excludes candidate payloads and
maps. Including them, the proposed five parts require, per point,
$30+8(h+5)$ payloads and $2(616n+7984)+128n(n+44)$ bytes. At two 2,048-row
points this is 2,188 payloads and 1,101,888,704 bytes, excluding manifests,
source artifacts, traces, reports and workspaces. The largest single payload
is 1,179,648 bytes. Reject a larger count before reading, even if a manifest
claims it. These maxima do not authorize resource use.

A synthetic 24/33-row fixture must yield 180 payloads and 636,304 bytes:
102,160 for the two factor parts and 534,144 for the three action parts.
Use invented global point numbers `(7,3)` in that order to distinguish
selection order from numeric sorting. There are 7 and 8 blocks, respectively;
the last coordinate widths are 8 and 1. Use the [analytic factor
fixture](factor-import.md) to generate the expected outputs independently.
Exercise distinct but equal-content repeats, a nontrivial native permutation,
gapped global indices and signed zeros. Test stale digests first;
then rebuild **synthetic** digests for structural faults to prove rejection
by the intended semantic check. Include duplicate keys, unknown roles,
wrong parent or point, extra bytes, a missing last correction, an added A
correction, a false repeat, a late read error, partial second point and
release before sealing. A wrong finite B correction with valid transport
must reach arithmetic comparison, not be called a checksum failure. For
example, zeroing B's paired correction while keeping both full responses
unchanged must fail the reference correction relative check for both probes.
