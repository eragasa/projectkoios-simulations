# Proposed numerical budgets for the QE overlap comparison

**Prospective software criteria, not approved tolerances or measured errors.**
These limits apply only to the [two-build driver design](reference-driver.md).
They test transfer of one discrete action. They say nothing about convergence
of a plane-wave cutoff, a historical eigensolver, a symmetry sector or a
material. Freeze the profile, constants, arithmetic and decision rules **before**
any native observation. If inadequate, report the stop; do not widen a bound
and rescore the same observations as confirmation.

## What is exact and what is uncertain?

Require exact source and probe identities, counts, integer maps, signed
coefficient bytes, A/B factors and A/B full outputs as in the driver design.
There is no numerical allowance for a wrong point, order, phase convention,
unit conversion, truncated channel or fallback UPF. Treat finite binary64
components as exact dyadic rationals only **after** those checks. The numerical
operator under comparison is

$$
B=[\beta_1\;\beta_2],\quad Q=\operatorname{diag}(Q_1,Q_2),\quad
A=BQB^\dagger,\quad S=I+A,\quad C_*=AX,\quad Y_*=X+C_*.
$$

Here $B$ denotes the projector matrix, not build B. Exact transport of the
unchanged factors has zero serialization error. Error in QE's construction
of those factors relative to a different build, historical calculation or
physical model is **unknown**, not zero. Do not add a guessed allowance.

For point association compare every component of $k$ and each reciprocal
column, in inverse bohr, across saved binary, scaled XML and live QE values.
Propose a ceiling of $2^{-40}$ inverse bohr (40 fractional bits on a unit
inverse-bohr scale). Require **also** a justified, possibly tighter enclosure
from the actual decimal writer, scale $2\pi/\mathrm{alat}$, unit conversions
and arithmetic. Propagate input intervals through that scale with a strictly
positive length denominator. Compare against the sum of the two sources'
absolute uncertainties for each pair, capped by the ceiling. Pass the ceiling
as an explicit typed decoder screen; perform the tighter checks separately.
Unknown writer precision or reconstruction error leaves association unresolved.
This is not a tolerance for changing a Miller label or a cutoff decision.
At the nonzero point require at least one active row with resolved site
contrast: enclose the distance of $(k+G)\cdot(\tau_1-\tau_2)/(2\pi)$ to
the nearest integer, with site positions converted to bohr, and require a
strictly positive lower endpoint. A common site phase cancels from a single
site's outer product; phase convention and column identity cannot be inferred
from the action residual alone.

## Independent arithmetic and decisions

Use the independent reading of the native arrays, not rounded diagnostics
from `QeUltrasoftResponse.compare`. For a probe block form scalar conjugate
sums, site products and the sum over all channels, with exact integer-scaled
real and imaginary components or verified outward intervals. For a coordinate
column, the first contraction is just the conjugated projector row. Stream
blocks; do not require a persistent dense matrix. Compute squared Frobenius
norms from component squares before rounding. Exact dyadic comparisons can
square both nonnegative sides. A floating-point norm displayed as zero is
not a zero witness. Stop on nonfinite data, unbounded arithmetic or loss of
the stated enclosure. Numerical primitives belong to Optimization; physical
and unitless quantities belong to PhysKit. No certified interval backend is
assumed to exist in the current provider.

For a test $d\le t$, pass if $d_+\le t_-$, fail if $d_->t_+$ and otherwise
report **unresolved**, where subscripts bound each quantity. For a strict
lower bound $d>t$ pass only if $d_->t_+$, fail if $d_+\le t_-$, otherwise
stop unresolved. A failed sufficient certificate is not proof that the
underlying physical property is false. Report every check independently;
no mean over probes, points or builds can rescue a failed or unresolved one.

### Action budgets

Every quantity below is dimensionless. Use $\|\cdot\|_F$ unless marked
otherwise. For each block **and each column** let

$$
M=\|\,|B|\,|Q|\,(|B|^T |X|)\,\|_F,\qquad
H_C=M,\qquad H_Y=M+\|X\|_F,
$$

where absolute values inside the product are entrywise complex moduli.
Enclose the moduli by directed square roots. $M$ bounds the sum before
cancellation; it is not a substitute for the correction norm. Set
$\alpha=2^{-39}$ and $\delta=2^{-32}$. For $Z=C,Y$ use the following tests:

| Comparison | Required upper bound on the Frobenius discrepancy |
|---|---|
| Each available observation and the candidate, separately, versus $Z_*$ | Both $\alpha H_Z$ and $\delta\lVert Z_*\rVert_F$ |
| Candidate versus direct reference (B for correction, A for full) | $4\delta\lVert Z_{\rm ref}\rVert_F$ |
| In B and in the candidate, separately, $Y-(X+C)$ evaluated without another rounded addition | $4\delta(\lVert X\rVert_F+\lVert C\rVert_F)$ |
| Direct rotated or consistently relabeled output versus transformed original | $4\delta$ times the transformed original norm, separately for each output |

The first test requires the **smaller** allowance. The second and fourth
compare two rounded paths: $2\delta/(1-\delta)<4\delta$ bounds their relative
difference if both obey the first relative test against the same nonzero
exact output up to a norm-preserving map. The third follows by the triangle
inequality using $Y_*=X+C_*$. Keep all direct tests to catch mismatched
blocks. Repeats in a fixed build must also match bitwise.

The relative target asks for 32 bits of normwise agreement, not 32 correct
bits per entry. The absolute floor is **zero**: an exact zero output requires
an exact zero observation and has no relative ratio. This deliberately
restricts qualification for cancellation-dominated probes. If the reference
norm cannot be separated from zero and equality cannot be established, stop
unresolved. A correction of $2^{-600}$ lost on addition to one can still be
resolved on its own; replacing it by zero fails the first test.

### Why a second, scale-dependent limit?

For sizing only, consider a conventional binary64 complex dot product with
round-to-nearest unit roundoff $u=2^{-53}$, no exceptional range events,
no reduced precision and at most $2k+2$ roundings along any real product
path for inner dimension $k$. Write $\gamma_j=ju/(1-ju)$ and
$g(k)=2\gamma_{2k+2}$. Expanding real and imaginary parts bounds each
component error by $\gamma_{2k+2}\sum_i |a_i||b_i|$ by Cauchy–Schwarz
on the paired real products. The factor two covers combining the components.
For a final dot product accumulating into $X$, include $|X|$ in this absolute
scale. Propagate entrywise absolute errors through the three contractions;
combining the two sites and adding the identity costs at most two further
scalar additions in the candidate. A conservative model coefficient is

$$
(1+g(2048))(1+g(18))(1+g(36))(1+u)^2-1
<9.36\times10^{-13}<2^{-39}.
$$

The 18 is the site block width; 36 bounds the final combined QE contraction.
This motivates $\alpha$; it does **not** certify the linked BLAS, reduction
order, underflow behavior or compiler. Use the independent discrepancy
checks even when that arithmetic model appears applicable. The relative
limit is 128 times $\alpha$, so high cancellation can make the relative
test stricter. Neither limit can be inferred from the other.

## Whole-basis and frame checks

For each point collect the coordinate columns logically as $C_E,Y_E$ in
saved order. For each available path compute $D_C=\|C_E-A\|_F$ and
$D_Y=\|Y_E-S\|_F$ from sums of squared errors over **only** the coordinate
blocks. These are also upper bounds on spectral discrepancies of those
column matrices. Do not assume a floating-point program acts linearly on
all other probes.

1. **Hermiticity and positivity.** Require exact Hermitian site blocks and
   the [positive lower bound](index.md) $L$ for the represented $S$. Check
   $\|C_E-C_E^\dagger\|_F\le2D_C$ and
   $\|Y_E-Y_E^\dagger\|_F\le2D_Y$ directly or by certified upper bounds.
   The factor two follows by subtracting the exact Hermitian matrix. Let $D$
   be the largest upper bound on either discrepancy across paths. Require
   $D<L/2$, retaining at least half the certified margin. Then the real part
   of the quadratic form of $Y_E$ or $I+C_E$ on any unit vector is at least
   $L-D$. Do not replace an observation by its Hermitian part. An unavailable
   $L$ stops qualification; another certificate requires separate review.
2. **Saved frame.** For saved columns $\Psi$, compute the exact represented
   defect $G=\|\Psi^\dagger Y_*(\Psi)-I\|_F$. For each observed full action
   on those columns let $e$ bound its discrepancy from $Y_*(\Psi)$. Require
   $G+\|\Psi\|_F e\le2^{-24}$ and require the directly evaluated observed
   Gram defect to be at most $2^{-24}$ as well. Submultiplicativity gives
   the allowance. The proposed 24-bit
   absolute screen reserves eight bits relative to the action target for
   contraction and frame error; it is a separate engineering requirement,
   **not** a derivation from an eigensolver tolerance. A failure does not
   identify whether the state, generator or action is responsible.
3. **Complex probes beyond the saved span.** For the two complex probes in
   the preflight let $z=x-\Psi(\Psi^\dagger\Psi)^{-1}\Psi^\dagger x$.
   Use a verified solve, not an explicit inverse or pseudoinverse. The saved
   Gram test below one with positive $S$ implies full column rank. Enclose
   the projection error. Require $\|z\|_2>2^{-8}\|x\|_2$ to limit the
   amplification of errors scaled by $\|x\|_2$ to a factor below 256 when
   measured relative to $\|z\|_2$. This does not bound solve error. Require
   both $\|Az\|_2$ and $\|Ax\|_2$ strictly above zero and above
   $128D\|z\|_2$ and $128D\|x\|_2$, respectively. This asks for seven bits
   of signal over the coordinate error bound. Include solve and contraction
   uncertainty in the intervals. For each direct correction on $x$, check
   $\|C(x)-C_E x\|_2\le e_C(x)+D_C\|x\|_2$ using its independent error
   bound $e_C(x)$. No inference from saved-band orthonormality alone.

## Limit on interpretation

The budgets above apply to **represented** factors and the stated observations.
They cannot supply a missing historical error bound. If a future comparison
claims transfer to a different generator, separately establish sitewise
spectral bounds $u_a,v_a$ on differences in $\beta_a,Q_a$ in the same
normalization. With $b_a=\|\beta_a\|_2$ and $q_a=\|Q_a\|_2$ the preflight's
additional operator allowance is

$$
E=\sum_a[(2b_a u_a+u_a^2)q_a+(b_a+u_a)^2v_a].
$$

It would consume $E$ of the positivity margin, $E\|X\|_F$ in action error
and $E\|\Psi\|_F^2$ in the Gram test. The two-build comparison supplies no
such $u_a,v_a$. No native result, historical metric, consumer threshold or
execution authorization follows from these proposed budgets.
