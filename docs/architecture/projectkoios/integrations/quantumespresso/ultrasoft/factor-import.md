# Contract for importing the represented ultrasoft factors

**Proposed, not implemented.** This is the factor part of the
[observation transport](observation-reader.md), profile
`qe-uspp-observations/1`. Synthetic exercises may establish a mapping and an
action for supplied numbers. They cannot establish the physical origin of
those numbers. No native factor, input, tolerance, observation hook or
execution is approved. The
[preflight](../saved_state/ultrasoft-reference-preflight.md) and
[normalization requirements](reference-driver.md) remain in force.

## Two independent uses of the same bytes

The candidate importer receives only the trusted plan, verified saved-state
inputs, A's isolated factor manifest and its payloads. Use the existing
[point decoder](../wavefunction/index.md) for the saved side. Construct the
candidate's saved-order factors by a label join. Do not accept a row map
from the exporter, decode B's factors for C, consult responses or infer a
missing column from the bands. Seal both points before reference disclosure.

The adjudicator separately reads **both** factor parts and the original
saved bytes. It must not call the candidate importer to establish their
agreement. Reconstruct the expected order by global-index rank and check
it against the independently read triples. Decode and validate channel axes
independently, then compare A and B's native payloads bitwise and compare
against C's saved-order factors under that map. Bind the factors actually
used by C through its sealed parent identity, importer revision and recorded
ordered factor digests. Reconstruct the corresponding typed candidate
records for comparison, not a new candidate response. If the candidate
handoff cannot be correlated, stop even if both actions agree.

## Exact factor payload inventory

For each point of each build, block zero has the following 15 roles in table
order. Each comma-separated role is a separate payload. Dimensions are in
**wire order**, first index varying fastest. `i64` is signed little-endian
int64, `f64` is little-endian IEEE binary64 and `c128` is an `f64` real then
imaginary pair. All reals must be finite. Parentheses with one dimension
mean a vector, including length one. No headers, alignment padding, implied
Hermitian entries or workspace rows. Check the exact lengths and hashes
before interpreting values. Re-encode the same ordered entries and compare
bytes, including both signs of zero, before conversion or rearrangement.

| Role | Type and shape | Axes and meaning |
|---|---|---|
| `mill` | `i64 (3,n)` | signed component, active native row; one triple per row |
| `igk`, `global` | `i64 (n)` each | local `igk_k` index and occupied `ig_l2g` value per row |
| `xk` | `f64 (3)` | Cartesian components in units of `tpiba` |
| `bg` | `f64 (3,3)` | Cartesian component, reciprocal column in units of `tpiba` |
| `tau` | `f64 (3,2)` | Cartesian component, source atom in units of `alat` |
| `alat` | `f64 (1)` | positive length in bohr |
| `omega` | `f64 (1)` | positive cell volume in cubic bohr |
| `atoms` | `i64 (3,2)` | `(ityp, nh(ityp), ofsbeta)` by source atom |
| `vkb-axis`, `qq-row`, `qq-column` | `i64 (3,18,2)` each | `(indv,nhtol,nhtolm)`, local channel, source atom |
| `vkb` | `c128 (n,36)` | native row, global expanded projector column |
| `qq-1`, `qq-2` | `f64 (18,18)` each | local channel row, local channel column of `qq_at` for that source atom |

The last three payloads preserve the unchanged native numerical convention.
At each build and point, the integer row data cost $40n$ bytes, the cell and
momentum data 160, the atom and three axis maps $48+2592$, and the factors
$576n+5184$. Total: $616n+7984$. A tile width, leading dimension, byte count
or UPF radial count is not an expanded projector count.

## Checks before constructing an overlap

1. **Provenance and coordinates.** Require the source occurrence, saved
   manifest, selected wavefunction, point number, spin and packing profile,
   executed cell, ordered sites, species and actual UPF identities. Require
   the build trace to bind the active `ngk`, `npwx`, local index domain,
   global map, interpolation settings and raw observations at the same
   point. Check `igk` values distinct, positive and in the traced local
   domain; correlate `mill` and `global` to that selection, not just their
   counts. Keep the trace as an external prerequisite; these 15 payloads do
   not contain the full reciprocal inventory. Check cell and sites against
   the frozen source, not a structure relaxed or reordered for comparison.
2. **Physical units.** Preserve raw values. Separately compute
   $k=(2\pi/\mathrm{alat})\,\mathrm{xk}$ and
   $G_j=(2\pi/\mathrm{alat})\,\mathrm{bg}(:,j)$ in inverse bohr and
   $r_a=\mathrm{alat}\,\mathrm{tau}(:,a)$ in bohr. Use PhysKit quantities
   and the [pairwise coordinate enclosures and site contrast](reference-budgets.md),
   including actual decimal writer precision. For a row with triple $m$,
   the site contrast in turns is
   $(\mathrm{xk}+\mathrm{bg}\,m)\cdot(\mathrm{tau}_1-\mathrm{tau}_2)$.
   Require a row with resolved noninteger contrast at the nonzero point.
   An unknown error source makes this unresolved. Never snap coordinates,
   substitute a nominal geometry or use the action to choose a phase.
3. **Rows.** Transpose the *axes* of `mill` into ordered `(n,3)` labels,
   not the order of triples. Require a bijection to the unique saved
   triples. For native row $i$ and saved position $j(i)$ require
   $j(i)=1+\#\{s:g_s<g_i\}$ for distinct positive `global` values $g_i$;
   gaps are allowed. With $(PX)_i=X_{j(i)}$, C uses $P^\dagger\mathrm{vkb}$.
   Equivalently, assign native row $i$ to saved row $j(i)$ exactly once.
   The adjudicator retains raw native factors and labels. Require the
   loaded-band input bytes of both builds to equal $P\Psi$ separately.
4. **Atoms.** Require two source atoms, exactly 18 local channels each and
   36 active columns. Compare `ityp` with the ordered species table, not an
   element symbol. Compute offsets by visiting species in source type order
   and atoms of each type in source atom order. `ofsbeta` counts preceding
   columns **from zero**; local channel $i=1,\ldots,18$ maps to one-based
   column `ofsbeta + i`. Require the two intervals disjoint and exhaustive.
   Return sites in source atom order, even when projector storage differs.
   Select `qq-1` and `qq-2` by source atom, never by sorted offset.
5. **Channels.** From each independently identified scalar ultrasoft UPF,
   visit radial projectors in source order. For one-based radial ordinal
   $p$ and angular momentum $l$, append $(p,l,l^2+m)$ for
   $m=1,\ldots,2l+1$ in QE real-harmonic order. This $m$ is a slot, not a
   signed magnetic number. Check the `vkb` column axis *and* the two local
   augmentation axes against this sequence independently. Repeated $l$ does
   not authorize exchanging radial functions. Reject one-sided or consistent
   but undeclared relabelings. Verify the trace connecting each declaration
   to the actual extraction loop; equality of three copied declarations
   cannot establish channel provenance.
6. **Normalization.** Require the independently reviewed trace from the
   actual UPFs through radial tables, real harmonics, volume, site phases,
   $(-i)^l$ and the **zero-transfer** `qq_at` construction. Never substitute
   `PP_Q`, use a triangular reconstruction, or apply another factor of
   volume, phase or length. Require exactly symmetric real site blocks;
   preserve their real bytes and insert positive-zero imaginary components.
   No symmetrization, channel rescaling, refitting or raw radial unit claim.

## Typed boundary and stops

For the proposed profile use the plan digest as `QeUltrasoftBasis.source_id`
with the one-based `ik` and detached Optimization int64 labels in the declared
order. The plan binds occurrence and attempt; a bare point number is not an
identity. Only after the normalization check, use finite PhysKit unitless
`ComplexMatrixQuantity` values for sites in the represented action. In each
`QeUltrasoftSiteFactors` set the one-based source atom, the checked 18-column
slice and the corresponding full site matrix. Derive projector and
augmentation channel tuples separately by matching the validated physical
labels to the expected local ordinals; both must be `(1,...,18)`. Preserve
the raw axis and source bindings outside these reduced integer IDs.

C's seal record must include per point and source atom the ordered hashes of
saved-order complex projector bytes and real augmentation bytes, in the
same first-index-fastest traversal. Bind the record to the plan, C manifest,
A factor manifest and candidate implementation. The independent reader
reconstructs and checks these hashes from A's bytes. A supplier's declaration
alone cannot attest to the executed code path. Require the
[positive lower bound](index.md) from `QeUltrasoftOverlap` in saved order.
An unavailable certificate stops import; it is not proof of indefiniteness.
An imported positive operator is not a qualified physical metric. Retain
source and mapping records, failed prerequisites and numerical outcomes
separately. The [streaming comparison](streaming-comparison.md) still checks
both direct signals after a represented Gram failure. Only the outside-span
and outside-signal checks depend on projecting onto the saved frame. Record
those omitted checks as unavailable, never as passes.

## Analytic factor fixture

Use invented 24- and 33-row points. For both, let the saved frame be
$(e_3,\ldots,e_{22})/2$. Assign the first ten channels at atom 1 the
columns $e_3,\ldots,e_{12}$, and those at atom 2 the columns
$e_{13},\ldots,e_{22}$, all with diagonal weight 3. At atom 1 take eight
copies of $u=e_1+i e_n$ with weight $1/16$ each. At atom 2 take eight
copies of $v=e_2-i e_{n-1}$ with weight $1/8$ each. Set other site entries
to zero. The literal correction is

$$
C_*(x)=3\sum_{j=3}^{22} e_j x_j
       +\tfrac12 u(x_1-i x_n)+v(x_2+i x_{n-1}).
$$

The saved Gram is the identity in the represented metric. The pair is
outside the saved span, with corrections $u$ and $2v$ and squared norms
2 and 8. The repeated columns deliberately conceal some channel swaps;
these are controls of association, not physical radial functions. An
invented coordinate control may take `bg` equal to the identity, `xk`
zero then $(1/4,0,0)$, `tau` columns zero and $(1/2,0,0)$, and a zero
Miller row. The nonzero point has distance $1/8$ from an integer in turns
on that row. Neither the supplied columns nor the coordinates claim a
physical relation to any calculation.

## Synthetic discriminators

- Use gapped indices and a non-self-inverse cyclic permutation. For four
  selected native rows with global indices `(40,10,20,30)` and the same
  four-row occupied set, the saved positions are `(4,1,2,3)`. Embedding this
  pattern in a larger profile requires all other indices to exceed 40.
  Permute equal coefficients to distinguish a missed label check from an
  action discrepancy. Reject a duplicate rank even when the triples match.
- For synthetic radial momenta `(0,0,1,1,2,2)` the channel counts are
  `(1,1,3,3,5,5)`. The two $l=2$ runs both have slots 5 through 9 but
  distinct radial ordinals 5 and 6. Exchange only the `qq-column` runs;
  require a binding error before multiplication, even with identical values.
- Use source atom types `(2,1)` with different projector columns and site
  weights. Expect offsets `(18,0)`. Swap the site blocks, duplicate an
  offset, inject a phase, change a signed zero or reverse only the row
  mapping. Require the corresponding identity or trace check to fail; if a
  common incorrect convention has no independent witness, report unresolved
  provenance instead of claiming detection from arithmetic alone.
