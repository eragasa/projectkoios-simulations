# Independent comparison of a synthetic ultrasoft point

**Software verification only.** The public actions in
`projectkoios.integrations.quantumespresso.ultrasoft.comparison` compare
supplied observations, not files or executables. They do not read native
states, authenticate builds, generate factors or authorize an occurrence.
The [reference preflight](../saved_state/ultrasoft-reference-preflight.md)
remains a stop. This small dense implementation exercises the proposed
[driver and budgets](https://github.com/eragasa/projectkoios-simulations/tree/7727bf72d6c51b302993c80c062474f26ecc1bd1/docs/architecture/projectkoios/integrations/quantumespresso/ultrasoft)
without assuming that they are approved or that a native metric exists.

## Inputs and association

`QeUltrasoftReferenceComparison` takes a positive [supplied-factor
overlap](index.md) in saved order, `original_sites` and `instrumented_sites`
in reference order, and `global_indices`, a detached int64 vector in that
reference order. Use one source label and one positive one-based point number.
The synthetic profile accepts 4–32 basis rows, 1–2 sites with 1–18 channels
each, exactly real Hermitian site blocks, and 2–20 independent saved columns
with fewer columns than rows. The small limits support discriminating
controls and complete coordinate sweeps, **not** production basis sizes.
The separate [streaming comparator](streaming-comparison.md) accepts
one-shot synthetic schedules through 2,048 rows; its scale and coverage
bounds are reported explicitly.

The comparator joins signed integer Miller triples and independently sorts
distinct positive global indices. Both must give the same mapping from saved
to reference rows. Gaps in the global indices are permitted. Both reference
site sequences must match the candidate's atom and channel order and factor
bytes after that mapping. Consistent channel permutations across all three
paths are allowed. Different source, point, support, units, factor bytes or
axis declarations are errors, not small numerical discrepancies.

For each block construct `QeUltrasoftProbeObservations` with:

- `original_probes` and `original_full`: the simulated unchanged build's
  unitless complex128 input and full response, in the declared reference order;
- `instrumented`: a `QeUltrasoftResponse` in reference order with bitwise
  identical input and full response and a separately supplied correction;
- `candidate`: another `QeUltrasoftResponse`, in saved order.

The two simulated builds share one declared reference layout. The caller must
supply the observations independently. These objects cannot establish the
truth of a source label, recover an undeclared channel map, detect fabricated
provenance or establish independence merely from distinct Python objects.

Call `comparison.execute(saved_bands=frame, observations=blocks)` with a
separately supplied `ComplexMatrixQuantity` frame and a tuple in this order:

1. The unmodified frame, then the first coordinate $e_1$.
2. One block $(e_1+i e_n,e_2-i e_{n-1})$, then $e_1$ again.
3. All coordinate columns in saved order in blocks of 16, with a short final
   block when needed.
4. The frame with its first two columns replaced by $(i\psi_2,-i\psi_1)$.

Coordinate and pair entries start at positive zero in both components. Apply
frame phases by swapping components and negating the appropriate component,
including zero. The input comparison preserves signed zeros. Repeated $e_1$
responses must match bitwise within each path. Malformed or incomplete
schedules and dependent frames raise; there is no partial point pass.

## What is independent?

The scalar calculation reads the original reference factors. It first forms
$Q_a\beta_a^\dagger$ and expands the rows of
$A=\sum_a\beta_aQ_a\beta_a^\dagger$ before acting on probes. In contrast,
the candidate projects each probe onto the site columns first. The comparator
calls neither `QeUltrasoftOverlap.execute` nor `QeUltrasoftResponse.compare`.
It uses the existing typed inputs, constructor positivity bound and common
normalization as prerequisites, not as independently verified physics.

The private calculation separates binary64 real and imaginary components
into exact `Fraction` values. Products, differences, squared norms and
unnormalized Euclidean orthogonalization are rational. For positive squared
modulus $s$, let $p,q$ be the bit lengths of its reduced numerator and
positive denominator. Put $e=\lfloor(p-q)/2\rfloor$ and $h=2^{e-96}$. With
$k=\lfloor\sqrt{\lfloor s/h^2\rfloor}\rfloor$ from integer square root,
$kh\le\sqrt{s}<(k+1)h$. Collapse an exact endpoint; zero is exact. This
also encloses sums of norms via the cross term. It does not round a squared
error into binary64, implement a general interval package or certify BLAS.

For both candidate and reference require each column **and** block to meet
both the $2^{-32}$ relative and the $2^{-39}$ scale-dependent action limits.
The correction scale is $\|\,|B|\,|Q|\,|B|^T|X|\,\|_F$ for concatenated
columns $B$ and block-diagonal $Q$; add $\|X\|_F$ for the full scale. Check
direct discrepancies, consistency with $X+C$ and the phased permutation
separately with coefficient $4\cdot2^{-32}$. A zero target has no positive
error floor. Agreement between two identical wrong observations is not enough.

Only the coordinate sweep contributes to whole-basis errors. Check the skew
defects and require the largest coordinate error to be strictly below half
the supplied positivity bound. Check the observed and propagated saved Gram
defects against $2^{-24}$. For the complex pair, check direct versus coordinate
responses and resolve the Euclidean outside-span component and its correction.
The squared outside component must exceed $2^{-16}$ times the squared input
norm. Both direct and outside correction norms must exceed 128 times the
largest coordinate error times their respective probe norms. This coverage
test does not replace physical orthonormality by Euclidean normalization.

## Reading a result

The immutable result identifies `source_id`, `point_index`, `outcome` and
all `checks`. Each check reports a subject, optional one-based block and
column, dimensionless lower endpoint `squared_value`, optional `squared_value_upper`
(otherwise the value is exact), and enclosing `squared_limits`. `column=None`
within a block means the entire block. `require_above` distinguishes strict
lower tests from inclusive upper tests. For upper tests pass only when the
upper value is at most the lower limit; fail only when the lower value exceeds
the upper limit. Reverse those decisions for strict lower tests. Intersecting
uncertainty that prevents either decision is `unresolved`. Any failure takes
precedence over unresolved checks, which take precedence over a pass.

A pass covers one supplied synthetic point. File association, site-phase and
coordinate evidence, independent native build identities, normalization,
resource limits, and any extension to native row counts remain separate.
