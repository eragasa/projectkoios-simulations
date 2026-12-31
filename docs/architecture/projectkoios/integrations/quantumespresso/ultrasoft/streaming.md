# Comparing a complete ultrasoft point without a dense oracle

**Proposed scaling strategy, not a new provider capability.** Retain the
[4–32 row comparator](comparison.md) as an independent small-case check.
Do not raise its limit: it constructs the full coordinate matrix and evaluates
that matrix on every coordinate column. At larger sizes the coordinate sweep
alone would require cubic work. The alternative below targets the
[reference driver](reference-driver.md) profile through 2,048 rows. It does
not authorize a state, build, export or calculation. The [reference
preflight](../saved_state/ultrasoft-reference-preflight.md) and [proposed
numerical budgets](reference-budgets.md) still apply.

## Keep the coordinate sweep, change the order of work

Let $n$ be the packed row count, $r=36$ the total number of projectors,
$b=20$ the saved band count and $w=16$ the coordinate block width. Work in
saved order after independently checking the exact Miller join against the
rank of each occupied global index. Set $B=[\beta_1\;\beta_2]$,
$Q=\operatorname{diag}(Q_1,Q_2)$, $A=BQB^\dagger$ and $S=I+A$. The
following identities concern the **represented** factors, not a historical
producer. Require the original and instrumented factor bytes, both channel
axes, normalization and input identities to agree before arithmetic.

1. Precompute $U=BQ$ from the original reference factors by independent
   scalar sums. Do not reuse the candidate's $B^\dagger X$ or its BLAS
   outputs. For consecutive saved coordinates $J$ of width at most $w$,
   evaluate just

   $$
   C_*(E_J)=U(B[J,:])^\dagger,\qquad Y_*(E_J)=E_J+C_*(E_J).
   $$

   Generate the identity entries by index. Do not construct $I_n$ or apply a
   dense $n\times n$ matrix to $E_J$. Never recover $C$ by subtraction.
2. For ordinary columns use $C_*(X)=B(U^\dagger X)$, valid because $Q$ is
   exactly Hermitian. Read each direct observation separately, including the
   phased frame and the complex pair. Do not synthesize a missing observed
   column from the coordinate sweep.
3. Accumulate exact squared errors and squared norms for each column, then
   sum those contributions for the block. Form each block's limits **after**
   summation. In particular, $H_Y=M+\|X\|_F$ is a sum of block norms, not
   the norm of a list of per-column allowances. Preserve full, correction,
   direct, consistency, rotation and repeat checks separately.
4. Accumulate $D_C^2$ and $D_Y^2$ for each path over coordinate blocks only.
   Save the observed columns $1,2,n-1,n$ for comparison with the two direct
   complex probes. Retain the frame responses for the rotation and Gram
   checks and the first $e_1$ response for the bytewise repeat. Release all
   other numerical tiles after their checks. Stream the immutable per-check
   diagnostics to a separate report, with their identities and decisions.

For exactly Hermitian $A$, the triangle inequality certifies
$\|C_E-C_E^\dagger\|_F\le2D_C$ and likewise for $Y_E,S$. This is an
**upper bound**, not a measured skew defect. If an observed skew norm is
required, verify the same external payloads again in transposed tile pairs,
counting both halves once each. Never symmetrize a response. Keep the strict
$D<L/2$ margin for the largest coordinate error bound $D$ and the supplied
positive lower bound $L$. If that bound is unavailable, stop.

The sweep requires $O(n^2r)$ scalar multiply-adds, plus
$O(nr^2+nrb+nb^2+b^3)$ arithmetic for factors, frames and small systems.
Working storage in scalar entries is $O(n(r+b+w)+r^2+b^2)$ if the input
and diagnostic streams are external. This is not a byte or runtime
guarantee: integer widths, Python allocation and any second pass matter.
The external response volume remains quadratic. Sampling coordinates would
lose the stated whole-basis bound.

## Exact sums and a conservative shortcut

Separate each finite binary64 component into a signed integer and a power of
two. Choose a common exponent per factor or tile from the actual components;
shift integers exactly before combining differently scaled quantities.
Complex products require signed real and imaginary sums, not magnitudes.
For example, if $B=2^{-p}B_0$ and $Q=2^{-q}Q_0$ for integer components,
the coordinate correction has exponent $-(2p+q)$. A general probe with
exponent $-s$ adds $s$ to the denominator exponent. Align observed and
exact components before differencing, square as integers and align the
squared scales before accumulation. Preserve signed-zero bytes for identity
checks before converting to integers. Do not cast through fixed-width integer
arrays or a rounded binary64 norm.

Even finite inputs can mix subnormal and near-maximum values. Bound bit
lengths, shifts, terms, work and memory before allocating; use checked
arbitrary-precision operations. A single binary64 value represented on the
$2^{-1074}$ grid can require 2,098 magnitude bits. A fixed grid that happens
to fit a synthetic fixture is not a native representation contract. If an
exact representation or outward enclosure exceeds the approved limits,
return **unresolved**. Do not silently discard small components.

For either target $Z_*=C_*,Y_*$ the entrywise triangle inequality gives
$\|Z_*\|_F\le H_Z$. Thus for an exact squared error $d^2$ the sufficient
screen

$$
2^{80}d^2\le\|Z_*\|_F^2
$$

implies both proposed limits: $d\le2^{-40}\|Z_*\|_F$, below the
$2^{-39}H_Z$ and $2^{-32}\|Z_*\|_F$ allowances for nonzero targets. This
reserves a factor two at the scale boundary. At zero the screen succeeds
only for exact equality. It applies separately to every path, output,
column and block. It cannot replace any direct comparison or coverage test.

The factor of two also protects agreement with the small comparator's
96-bit root grid. Its positive modulus lower endpoint is at least
$\rho=1-2^{-95}$ times the exact modulus: the grid spacing divided by the
root is at most $2^{-95}$ by the numerator and denominator bit lengths.
A scale term contains three such moduli (two projectors and one probe);
$|Q|$ is exact here. Thus the lower squared correction scale is at least
$\rho^6 M^2>M^2/2$ for $M>0$. The lower squared full scale includes
$\|X\|_F^2$ plus this lower squared scale and a nonnegative cross term.
Even ignoring that cross term it is at least $H_Y^2/4$, since
$(a+b)^2\le2(a^2+b^2)$. The shortcut therefore cannot turn an unresolved
small-oracle scale comparison into a pass under these conventions.

**Missing the screen is not failure.** Use the original relative test and
the full directed modulus enclosure. Apply the lower or upper endpoint of
each nonnegative entry in

$$
|B|\,\bigl(|Q|\,(|B|^T|X|)\bigr)
$$

with exact rational operations between endpoints, then accumulate squared
entries. For coordinate columns select rows of $|B|$ in the first contraction.
With the same component enclosures these endpoints equal those obtained by
expanding $|B||Q||B|^T$ first, by distributivity and nonnegativity. Use the
same enclosed cross term for the full scale as the small comparator. If any
column requires the fallback, retain or recompute the **whole** block's
scale whenever its block screen also misses. Do not replace an intersecting
interval by its midpoint. Record which bound decided each check; a sufficient
screen is not an evaluation of the full scale.

## Certify an approximate outside-span solve

Exact rational orthogonalization of a long dense frame can create large
intermediate denominators. Instead, let $\Psi$ be the saved frame. Require
$S$ positive and the saved Gram checks first. Let $g<1$ bound
$\|\Psi^\dagger S\Psi-I\|_F$, using the represented action. Set

$$
K=\sum_a\|\beta_a\|_F^2\|Q_a\|_\infty,\qquad H=\Psi^\dagger\Psi,
$$

where the infinity norm is the maximum absolute row sum. Hermiticity gives
$\|Q_a\|_2\le\|Q_a\|_\infty$, so $\|A\|_2\le K$ and
$H\succeq (1-g)I/(1+K)$. The latter follows by bounding
$\|\Psi v\|_S^2$ below by $(1-g)\|v\|_2^2$ and above by
$(1+K)\|\Psi v\|_2^2$.

For either complex probe $x$, obtain a tentative solution $t$ of
$Ht=\Psi^\dagger x$. Recompute $\widehat z=x-\Psi t$ and
$h=\Psi^\dagger\widehat z$ **independently** with exact or enclosed
arithmetic on the represented $t$. For the true Euclidean residual $z$,
$\widehat z-z=\Psi H^{-1}h$, hence

$$
\|\widehat z-z\|_2^2=h^\dagger H^{-1}h
\le\frac{1+K}{1-g}\|h\|_2^2=\eta^2.
$$

No explicit inverse, rank truncation or solver error claim is needed.
Enclose $\|z\|_2$ by $\|\widehat z\|_2\pm\eta$ and $\|Az\|_2$ by
$\|A\widehat z\|_2\pm K\eta$, intersecting norms with the nonnegative
axis. Use the lower signal and upper uncertainty for the strict tests. In
particular, sufficient conditions are

$$
\|\widehat z\|_2>\eta+2^{-8}\|x\|_2,\qquad
\|A\widehat z\|_2>K\eta+128D(\|\widehat z\|_2+\eta).
$$

Check the direct signal and the coordinate reconstruction separately.
Failure of a sufficient condition alone means **unresolved**, not a proof
that the signal is absent. A more accurate solve may be attempted only
under a prospectively bounded refinement policy. Never weaken a limit.

## Synthetic verification targets

These are reproducible test **designs**, not native observations or an
execution request. Use small points to compare all decisions with the dense
implementation, including equality, overlapping intervals, frame phases,
signed zeros, repeated inputs, missing final blocks and deliberate faults.
For a scale exercise use 1,243, 1,272 and 2,048 rows independently. The last
coordinate block widths are respectively 11, 8 and 16. With the rotation,
each point has $n+44$ columns and $\lceil n/16\rceil+5$ blocks.

- **Complete sweep.** Construct 20 orthonormal Walsh columns $F$ supported on
  rows 3 through 1,026. For zero-based support index $i$ and column $j$,
  let $c_{ij}$ count the bit positions where both $\lfloor i/32\rfloor$
  and $j$ have a one. Set the entry to $(-1)^{c_{ij}}/32$.
  In 16 additional complex columns $V$, use opposite entries on adjacent
  pairs of support rows, so $V^\dagger F=0$. At each site use ten distinct
  columns from $F$ and eight from $V$, with weights $3I$ and a real symmetric
  strictly diagonally dominant positive block. With $R$ the two latter
  blocks together, $A=3FF^\dagger+VRV^\dagger$ and $\Psi=F/2$ has exact
  $S$-Gram identity. Both complex probes have zero Euclidean projection on
  $F$. Supply an independent synthetic response by a literal frame term and
  separate real products for the real and imaginary parts of the second
  term. Require resolved signals, not just orthogonal inputs.
- **General frame.** Separately exercise dense complex projectors and a
  non-Euclidean-orthonormal 20-column frame. Compute the represented Gram
  defect and the residual bounds above. Perturb the tentative coefficients
  without changing the probe or factors: a loose residual must not give a
  positive coverage verdict. Do not transfer a coordinate bound from the
  Walsh fixture to this different operator.
- **Fallback.** Check a correction at the exact scale boundary, the adjacent
  larger binary64 response, a modulus enclosure straddling equality,
  cancellation where only the relative test fails, subnormal omissions and
  exact zero. Inject a wrong global rank and a last-column error. An
  incomplete stream never yields a point pass.

## Local sizing observations

A scratch prototype against Simulations `3ac1dc53` used the Walsh fixture
above. These are single-process observations, **not** a maintained benchmark,
resource limits or complete point qualifications. Each row is a fresh
process on an Apple M4 with 24 GiB, macOS arm64, Python 3.14.6 and NumPy
2.5.4 (Accelerate, `VECLIB_MAXIMUM_THREADS=1`). Wall time and maximum
resident size are from `/usr/bin/time -l`, including imports, fixture setup,
`QeUltrasoftOverlap.execute`, synthetic reference generation and checking.

| Rows | Blocks | Columns | Wall (s) | Peak RSS (MiB) | Largest column relative error |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,243 | 83 | 1,287 | 14.34 | 113.9 | $1.99\times10^{-16}$ |
| 1,272 | 85 | 1,316 | 15.70 | 116.8 | $2.19\times10^{-16}$ |
| 2,048 | 133 | 2,092 | 39.15 | 146.2 | $2.46\times10^{-16}$ |

The last column takes the maximum over both paths and both outputs against
represented targets. The prototype used `default_rng(9721 + n)`, fixed
binary grids for projectors, weights and comparisons ($2^{-60}$,
$2^{-55}$ and $2^{-220}$), and checked the scaled components for integrality.
It used the analytic frame action and streamed every coordinate. All action
screens succeeded, so these times **exclude** the general modulus fallback.
The largest whole-coordinate error was below $3.4\times10^{-15}$. Neither
file authentication, dual-build ingestion, report persistence nor arbitrary
exponent handling was measured. Smaller 24- and 32-row variants with two
bands agreed with the dense comparator on the point pass. Separately, both
squared-scale endpoints matched the dense expansion on 65 small columns;
the seven boundary controls distinguished scale failures, relative failures
and unresolved equality.

A separate dense-frame experiment at the three larger sizes used a conditional
$D\le2^{-30}$ for coverage sizing, **not** a measured coordinate bound for
those frames. All six tentative projections gave $\eta<3.1\times10^{-16}$.
Adding one to every tentative coefficient left all six sufficient screens
inconclusive. No conclusion about a native projection follows. These scratch
results motivate maintained controls; they are not retained reference data.
The local script SHA-256 identities (not distributed implementations) are:

- Sweep: `bc7f9fd1affe4dc13a6d7913d558b7b11951ce2659b7b89c89c186842ffadc53`.
- Frame: `3be31880cf4e8b300d49f39bebe7f1f520c76e760018ac9e508f1532e34c4e8a`.
- Shared fixture: `a5b48e7d5d138368cb03726d8ad8821cd792ca2dc5372c6cf06d4ef373d13b4b`.
- Boundaries: `5bc9fe534021902ebbd0f01a3924f3e0d733e086efc095e3615fc4fa037ca936`.

Before a maintained implementation, freeze the payload reader, byte and work
limits, crash handling, peak-memory accounting, test vectors and comparison
with the small oracle. Keep reusable exact numerical capabilities with
Optimization and QE associations and decisions in Simulations. A fast
synthetic sweep cannot establish native normalization, historical equivalence,
physical symmetry or permission to use a saved state.
