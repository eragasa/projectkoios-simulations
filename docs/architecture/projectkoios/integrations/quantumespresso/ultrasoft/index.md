# Verifying an overlap from supplied factors

**Synthetic verification only.** This method answers two questions: do the
supplied factors define a positive overlap on the full declared basis, and
how closely does their action reproduce separately supplied probe responses?
It cannot extract factors from a UPF, certify a QE build, or establish that
those factors belong to an actual saved state. The [native qualification
requirements](../saved_state/wavefunction-metric-requirements.md) still apply.
The proposed [reference driver](reference-driver.md) and [numerical
budgets](reference-budgets.md) describe a future comparison, not an
implemented or approved native reference. The proposed [observation
reader](observation-reader.md) and [factor import](factor-import.md)
contracts separate trusted byte acquisition from numerical comparison.

The [synthetic observation reader and factor importer](synthetic-observations.md)
connect invented two-point byte streams to this action and the independent
streaming comparison. They accept no QE restart path or executable.

## Representation

The public owners below live in
`projectkoios.integrations.quantumespresso.ultrasoft.overlap`.

- `QeUltrasoftBasis` associates a caller-supplied source label and positive
  one-based point number with an ordered, unique $n\times3$ matrix of Miller
  indices. Optimization's `immutable_int64_array` detaches the labels. A
  matching declaration checks correlation, not the truth of the labels.
- `QeUltrasoftSiteFactors` binds one atom's $n\times r_a$ projector matrix
  $\beta_a$ and $r_a\times r_a$ Hermitian augmentation $Q_a$ to that basis.
  Both are PhysKit `ComplexMatrixQuantity` values with `Unitless()` under
  the synthetic normalization. This is not a unit assignment to native UPF
  radial functions. The two independent channel declarations must agree
  exactly, including order. Each is a permutation of $1,\ldots,r_a$; numbers
  distinguish radial and angular copies even at the same angular momentum.
- `QeUltrasoftOverlap` requires nonempty site blocks in consecutive one-based
  atom order. Its constructor checks a sufficient lower bound below. Missing
  evidence does not select the identity metric.
- `QeUltrasoftResponse` binds the common basis, probes, full response and
  correction as separate observations. The three blocks are finite, unitless
  complex128 matrices with the same nonempty shape. No reference is generated
  from its own comparison target.

The bounded profile allows up to 65,536 basis rows, 1,024 columns and 1,048,576
entries per projector or probe block. Counts and labels reject Boolean and
string substitutes. A change of basis order requires a corresponding change
of every affected block. No sorting, phase choice or channel assignment is
inferred from dimensions.

## Positivity on the whole basis

For a single site write $q_{ij}=(Q_a)_{ij}$ and $z=\beta_a^\dagger x$.
Hermiticity makes the diagonal real. Each off-diagonal pair contributes at
least $-(|\Re q_{ij}|+|\Im q_{ij}|)(|z_i|^2+|z_j|^2)$ to
$z^\dagger Q_a z$. Thus define

$$
d_{ai}=\max\left(0,\sum_{j\ne i}(|\Re q_{ij}|+|\Im q_{ij}|)-q_{ii}\right).
$$

Discarding positive row margins and using
$|z_i|^2\leq\|\beta_{ai}\|_2^2\|x\|_2^2$ for column $\beta_{ai}$ gives

$$
x^\dagger S x\geq L\|x\|_2^2,\qquad
S=I+\sum_a\beta_a Q_a\beta_a^\dagger,\qquad
L=1-\sum_{a,i}d_{ai}\|\beta_{ai}\|_2^2.
$$

The implementation evaluates $L$ with exact rational arithmetic on the
supplied binary64 components. `positive_lower_bound` rounds down to a
unitless binary64 scalar. Both the exact bound and its reported value must
be strictly positive. No projector-rank estimate or small-direction deletion
is required. This is a bound on the **represented factors**, not on errors in
those factors or in floating-point application.

Failure is inconclusive: for $\beta=I_2$ and $Q$ with zero diagonal and
upper entry $-3i/4$, the exact minimum of $S$ is $1/4$, but $L=-1/2$. The
constructor stops rather than rejecting the physical model or repairing it.

## Action and comparison

`overlap.execute(basis=basis, probes=X)` recomputes all the amplitudes
$\beta_a^\dagger X$ and returns both

$$
C=\sum_a\beta_a Q_a(\beta_a^\dagger X),\qquad Y=X+C.
$$

The action uses complex128 matrix products, not exact arithmetic. It does not
assemble the dense overlap. Nonfinite intermediates and reported arithmetic
failures stop evaluation. This is not a rounding-error certificate. In
particular, do not recover $C$ by subtracting $X$ from the rounded $Y$.

`response.compare(reference=reference)` requires identical declared basis
and probes. For each of $Y,C$ separately it returns the absolute Frobenius
error, the reference norm and their ratio, with `None` for the ratio at zero
reference norm. Scale by the largest absolute real or imaginary component
before the Optimization Frobenius reduction to avoid losing an entire tiny
block to squaring. Reject overflow or a nonzero error ratio rounded to zero.
These are diagnostics, not automatic acceptance decisions. The caller owns
reference independence, input association and numerical error budgets.

For a frame expected to be orthonormal, `response.orthonormality_defect()`
reports $\|X^\dagger Y-I\|_F$. A probe orthogonal to all projectors sees
only the identity even for a nonzero correction. Check independent complex
columns beyond the frame as well.

## Discriminating controls

- With $\beta=(1,i)^T$ and $Q=[1/2]$, the off-diagonal entries of $S$ are
  $-i/2$ and $i/2$. The vectors $(1,-i)^T$ and $(1,i)^T$ have eigenvalues
  one and two. Reusing amplitudes from the first probe fails the second.
- With identity probes, omitting that correction gives a relative full error
  $1/\sqrt5$ and a relative correction error of one. With $\beta=e_1$ and
  $Q=[2^{-600}]$, the rounded full error can be zero while the relative
  correction error is still one.
- Two-site tests exercise complex mixing and paired channel permutations;
  unpaired channel, point, source and basis declarations are rejected.

The [independent synthetic comparison](comparison.md) checks separately
supplied responses against a scalar expansion in saved order, including a
complete coordinate sweep and probes outside the saved span. The separate
[streaming comparator](streaming-comparison.md) implements the
[streaming strategy](streaming.md) on synthetic schedules through 2,048
rows without increasing the dense comparator's 32-row limit.

The [wavefunction decoder](../wavefunction/index.md) supplies no physical
projectors or augmentation matrices. These controls do not verify a native
metric or authorize a calculator occurrence.
