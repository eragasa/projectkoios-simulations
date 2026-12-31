# Streaming comparison of supplied synthetic responses

`QeUltrasoftStreamingComparison` in
`projectkoios.integrations.quantumespresso.ultrasoft.streaming` checks one
complete synthetic point with **4–2,048 rows**, 2–20 saved columns (fewer
than rows), and one or two sites with 1–18 channels each. It is not an
observation reader, factor generator, build verifier or calculator runner.
The [native preflight](../saved_state/ultrasoft-reference-preflight.md)
remains a stop. The [numerical limits](reference-budgets.md) are software
controls, not approved native thresholds.

## Calling the action

Use the same typed constructor inputs and `QeUltrasoftProbeObservations` as
the [small dense comparator](comparison.md). For example, given a supplied
positive overlap, two separately declared reference factor tuples, an int64
vector of occupied global indices, a unitless complex128 frame, and a stream
of observations:

```python
from projectkoios.integrations.quantumespresso.ultrasoft.streaming import (
    QeUltrasoftStreamingComparison,
)

comparison = QeUltrasoftStreamingComparison(
    candidate_overlap=overlap,
    original_sites=original_sites,
    instrumented_sites=instrumented_sites,
    global_indices=global_indices,
)
result = comparison.execute(saved_bands=frame, observations=blocks)
```

`blocks` may be a one-shot iterable. Supply the frame, $e_1$, the complex
pair, $e_1$ again, **all** coordinates in blocks of 16 (last possibly short)
and the phased frame. End the stream immediately afterward. A point verdict
requires successful exhaustion, including any trailer verification performed
by the caller. A malformed block, missing or extra data, or a source error
raises; no partial result is returned. The caller owns the stream lifetime.
Use a lazy source to avoid retaining all observations in the caller.

Both comparators use the same factor, row, source, probe-byte and repeat
checks. The streaming action checks each block before using it, rather than
loading the whole schedule first. Signed zeros matter to identity checks.
Neither path calls the supplied action to regenerate missing evidence. The
streaming path uses original reference factors after the Miller join and
independent packed-rank check; it does not prove the truth of their labels.

## Arithmetic and results

The result exposes `source_id`, `point_index`, `checks` and `outcome` with
the same one-based indices and squared rational diagnostic convention as the
small comparator. Failure takes precedence over unresolved, then pass. The
following differences matter when comparing the two reports:

- For real symmetric $Q$, form $U=BQ$ once and use $B(U^\dagger x)$.
  For a coordinate select one conjugated row of $U$ instead of multiplying
  by an identity column. Each complex vector uses two integer component
  sequences and a common power-of-two denominator derived from the actual
  binary64 values. Align exponents before summing or subtracting. No fixed
  integer width, floating norm, subtraction of rounded full outputs to obtain
  corrections, or dense overlap matrix is needed.
- `scale screen` reports the sufficient **squared** limit
  $2^{-80}\|Z_*\|_F^2$, not the full modulus scale. The triangle inequality
  gives $\|Z_*\|_F\le H_Z$. If every column clears this stricter screen,
  the block clears it by addition. Otherwise **the whole tile** reports
  `scale` instead: both directed modulus endpoints are evaluated by exactly
  contracting the nonnegative factors, using the dense oracle's 96-bit root
  enclosure. A missed screen is not a failed check. Both paths still require
  the separate relative, direct and consistency checks, with no positive
  floor at a zero target.
- Only the coordinate tiles contribute to the four squared error sums.
  `Hermiticity bound` reports $[0,4D_Z^2]$ for the squared skew defect
  because the represented target is exactly Hermitian. It is not a measured
  skew norm. The strict positivity test uses the largest discrepancy across
  both paths and both outputs. Four selected observed columns suffice for
  the two direct probe consistency checks.
- A represented saved Gram defect above $g=2^{-24}$ forces failure through
  the propagated Gram checks. The direct signals are still checked for both
  probes; only the outside-span and outside-signal checks require projection.
  This includes dependent frames, which the small comparator instead rejects
  during exact orthogonalization. Both directly observed Gram defects are
  checked independently of the propagated bounds.
- For a verified frame, a binary64 solve proposes coefficients $t$ for the
  Euclidean projection. A floating breakdown or nonfinite proposal uses
  $t=0$ as an **untrusted** trial, not an assumed zero projection. Recompute
  $\widehat z=x-\Psi t$ and $h=\Psi^\dagger\widehat z$ exactly. With
  $K=\sum_a\|\beta_a\|_F^2\|Q_a\|_\infty$, the maximum absolute row sum
  convention and Hermitian site blocks give $\|S-I\|_2\le K$. Hence
  $\Psi^\dagger\Psi\succeq(1-g)I/(1+K)$. The squared distance from
  $\widehat z$ to the true outside component is at most
  $\eta^2=(1+K)\|h\|_2^2/(1-g)$. Enclose the outside norm and its
  correction using radii $\eta$ and $K\eta$, respectively, before applying
  the strict tests. A loose enclosure can return `unresolved` where exact
  projection decides; it is not evidence of absence. No pseudoinverse,
  direction deletion or retry with relaxed limits is used.

The method follows the [proposed scaling design](https://github.com/eragasa/projectkoios-simulations/blob/b6215d2c39afc8c868e1a85e25b1c36f784eec61/docs/architecture/projectkoios/integrations/quantumespresso/ultrasoft/streaming.md).
The implementation keeps the immutable scalar diagnostics in memory rather
than persisting a report. At fixed channel count, frame size and tile width,
working storage and the diagnostic count grow linearly with basis size;
coordinate work and total input volume remain quadratic. Integer widths,
scale fallback and caller storage affect actual cost. These shape limits
are not memory or time guarantees. There is no authenticated payload reader,
resource supervisor, external report format or historical-transfer claim.
