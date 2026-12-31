"""Independent scalar arithmetic for small, synthetic QE overlap comparisons."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isqrt
from typing import Literal

from projectkoios.numerics.numpy.typing import Complex128Array

from .overlap import QeUltrasoftSiteFactors

# Each pair holds exact real and imaginary parts of a coefficient.
type _Entry = tuple[Fraction, Fraction]
type _Column = tuple[_Entry, ...]
type _Block = tuple[_Column, ...]  # column-major
type _Bounds = tuple[Fraction, Fraction]
_ZERO = Fraction(0)
_ALPHA = Fraction(1, 2**39)
_DELTA = Fraction(1, 2**32)


def _columns(values: Complex128Array, /) -> _Block:
    return tuple(
        tuple((Fraction(float(z.real)), Fraction(float(z.imag))) for z in col)
        for col in values.T
    )


def _inner(left: _Column, right: _Column, /) -> _Entry:
    real = imag = _ZERO
    for (a, b), (c, d) in zip(left, right, strict=True):
        real += a * c + b * d
        imag += a * d - b * c
    return real, imag


def _difference(left: _Column, right: _Column, /) -> _Column:
    return tuple((a - c, b - d) for (a, b), (c, d) in zip(left, right, strict=True))


def _squared(col: _Column, /) -> Fraction:
    return sum((a * a + b * b for a, b in col), _ZERO)


def _root(square: Fraction, /) -> _Bounds:
    """Enclose a modulus on a dyadic grid relative to its own exponent."""
    if not square:
        return _ZERO, _ZERO
    exponent = (square.numerator.bit_length() - square.denominator.bit_length()) // 2
    step = Fraction(2) ** (exponent - 96)
    lower = isqrt(square // (step * step)) * step
    return lower, lower if lower * lower == square else lower + step


def _sum_limit(left: Fraction, right: Fraction, /) -> _Bounds:
    """Enclose (sqrt(left) + sqrt(right)) squared, including the cross term."""
    low, high = _root(left * right)
    return left + right + 2 * low, left + right + 2 * high


@dataclass(frozen=True, slots=True, kw_only=True)
class _Check:
    """A dimensionless squared comparison, with one-based block and column labels."""

    subject: str
    squared_value: Fraction
    squared_limits: _Bounds
    squared_value_upper: Fraction | None = None
    block: int | None = None
    column: int | None = None
    require_above: bool = False

    @property
    def outcome(self) -> Literal["pass", "fail", "unresolved"]:
        lower, upper = self.squared_limits
        upper_value = self.squared_value_upper
        if (self.squared_value if upper_value is None else upper_value) <= lower:
            return "fail" if self.require_above else "pass"
        if self.squared_value > upper:
            return "pass" if self.require_above else "fail"
        return "unresolved"


@dataclass(frozen=True, slots=True, kw_only=True)
class _ActionColumns:
    """One correlated probe block and its two separately supplied responses."""

    probes: _Block
    candidate_full: _Block
    candidate_correction: _Block
    reference_full: _Block
    reference_correction: _Block

    def checks(
        self,
        *,
        block: int,
        column: int | None,
        exact: _Block,
        scales: tuple[_Bounds, ...],
    ) -> tuple[_Check, ...]:
        # Flatten only the selected columns. Sum squares before forming any
        # block allowance; a block pass never replaces individual decisions.
        selected = range(len(self.probes)) if column is None else (column - 1,)

        def entries(values: _Block) -> _Column:
            return tuple(z for i in selected for z in values[i])

        results: list[_Check] = []

        def record(subject: str, square: Fraction, limits: _Bounds) -> None:
            results.append(
                _Check(
                    subject=subject,
                    squared_value=square,
                    squared_limits=limits,
                    block=block,
                    column=column,
                )
            )

        x = entries(self.probes)
        correction = entries(exact)
        full = tuple(
            (a + c, b + d) for (a, b), (c, d) in zip(x, correction, strict=True)
        )
        x_norm = _squared(x)
        low = sum((scales[i][0] for i in selected), _ZERO)
        high = sum((scales[i][1] for i in selected), _ZERO)
        full_scale = _sum_limit(x_norm, low)[0], _sum_limit(x_norm, high)[1]
        for role, target, scale, candidate, reference in (
            (
                "full",
                full,
                full_scale,
                entries(self.candidate_full),
                entries(self.reference_full),
            ),
            (
                "correction",
                correction,
                (low, high),
                entries(self.candidate_correction),
                entries(self.reference_correction),
            ),
        ):
            limit = _DELTA**2 * _squared(target)
            for name, observed in (("candidate", candidate), ("reference", reference)):
                error = _squared(_difference(observed, target))
                record(f"{name} {role} relative", error, (limit, limit))
                record(
                    f"{name} {role} scale",
                    error,
                    (_ALPHA**2 * scale[0], _ALPHA**2 * scale[1]),
                )
            direct = 16 * _DELTA**2 * _squared(reference)
            record(
                "direct " + role,
                _squared(_difference(candidate, reference)),
                (direct, direct),
            )
        for name, y, c in (
            ("candidate", self.candidate_full, self.candidate_correction),
            ("reference", self.reference_full, self.reference_correction),
        ):
            observed_c = entries(c)
            error = _squared(_difference(_difference(entries(y), x), observed_c))
            a, b = _sum_limit(x_norm, _squared(observed_c))
            record(
                name + " consistency", error, (16 * _DELTA**2 * a, 16 * _DELTA**2 * b)
            )
        return tuple(results)


@dataclass(frozen=True, slots=True, kw_only=True)
class _OverlapOracle:
    """Expand the site action by scalar channel pairs, never candidate amplitudes."""

    # Rows of A and the two endpoint matrices for |B| |Q| |B|^T.
    rows: tuple[_Column, ...]
    scales: tuple[tuple[_Bounds, ...], ...]

    @classmethod
    def expand(
        cls, *, sites: tuple[QeUltrasoftSiteFactors, ...], order: tuple[int, ...]
    ) -> _OverlapOracle:
        rows = [[(_ZERO, _ZERO) for _ in order] for _ in order]
        scales = [[(_ZERO, _ZERO) for _ in order] for _ in order]
        for site in sites:
            beta = _columns(site.projectors.magnitude[list(order)])
            moduli = tuple(tuple(_root(a * a + b * b) for a, b in col) for col in beta)
            # Q is real. Form Q B^dagger first, independently of any probes.
            for i, weights in enumerate(site.augmentation.magnitude.real):
                q = tuple(Fraction(float(w)) for w in weights)
                for s in range(len(order)):
                    real = imag = lower = upper = _ZERO
                    for j, weight in enumerate(q):
                        if weight:
                            c, d = beta[j][s]
                            real += weight * c
                            imag -= weight * d
                            lower += abs(weight) * moduli[j][s][0]
                            upper += abs(weight) * moduli[j][s][1]
                    for r, (a, b) in enumerate(beta[i]):
                        if not (a or b):
                            continue
                        u, v = rows[r][s]
                        rows[r][s] = u + a * real - b * imag, v + a * imag + b * real
                        lo, hi = scales[r][s]
                        scales[r][s] = (
                            lo + moduli[i][r][0] * lower,
                            hi + moduli[i][r][1] * upper,
                        )
        return cls(rows=tuple(map(tuple, rows)), scales=tuple(map(tuple, scales)))

    def correction(self, *, probe: _Column) -> _Column:
        # _inner conjugates its first argument; supply the conjugated row.
        return tuple(_inner(tuple((a, -b) for a, b in row), probe) for row in self.rows)

    def _scale(self, *, probe: _Column) -> _Bounds:
        lengths = tuple(_root(a * a + b * b) for a, b in probe)
        lower = upper = _ZERO
        for row in self.scales:
            lo = hi = _ZERO
            for (a, b), (c, d) in zip(row, lengths, strict=True):
                lo += a * c
                hi += b * d
            lower += lo * lo
            upper += hi * hi
        return lower, upper

    def checks(self, *, block: int, observations: _ActionColumns) -> tuple[_Check, ...]:
        exact = tuple(self.correction(probe=x) for x in observations.probes)
        scales = tuple(self._scale(probe=x) for x in observations.probes)
        return tuple(
            check
            for column in (None, *range(1, len(exact) + 1))
            for check in observations.checks(
                block=block, column=column, exact=exact, scales=scales
            )
        )
