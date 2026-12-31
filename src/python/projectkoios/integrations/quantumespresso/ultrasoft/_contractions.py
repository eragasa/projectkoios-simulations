"""Exact contractions of the represented scalar QE factors, one probe at a time."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from operator import mul

import numpy as np

from projectkoios.numerics.numpy.typing import Complex128Array

from ._adjudication import _ZERO, _root
from .overlap import QeUltrasoftSiteFactors

type _Parts = tuple[int, ...]


def _dot(left: _Parts, right: _Parts, /) -> int:
    return sum(map(mul, left, right, strict=True))


@dataclass(frozen=True, slots=True)
class _WaveColumn:
    """Complex coefficients in units of 2**(-bits); no floating norm or rescaling."""

    real: _Parts
    imag: _Parts
    bits: int

    @classmethod
    def from_values(cls, values: Complex128Array, /) -> _WaveColumn:
        parts = [
            v.as_integer_ratio() for v in values.real.tolist() + values.imag.tolist()
        ]
        bits = max(d.bit_length() for _, d in parts) - 1
        integers = tuple(a << (bits + 1 - d.bit_length()) for a, d in parts)
        n = len(values)
        return cls(integers[:n], integers[n:], bits)

    def aligned(self, bits: int, /) -> _WaveColumn:
        shift = bits - self.bits
        if not shift:
            return self
        return _WaveColumn(
            tuple(a << shift for a in self.real),
            tuple(b << shift for b in self.imag),
            bits,
        )

    def combine(self, other: _WaveColumn, /, *, sign: int = 1) -> _WaveColumn:
        bits = max(self.bits, other.bits)
        a, b = self.aligned(bits), other.aligned(bits)
        return _WaveColumn(
            tuple(x + sign * y for x, y in zip(a.real, b.real, strict=True)),
            tuple(x + sign * y for x, y in zip(a.imag, b.imag, strict=True)),
            bits,
        )

    def phased(self, *, sign: int) -> _WaveColumn:
        """Multiply by sign times i."""
        return _WaveColumn(
            tuple(-sign * b for b in self.imag),
            tuple(sign * a for a in self.real),
            self.bits,
        )

    def squared(self) -> Fraction:
        return Fraction(
            _dot(self.real, self.real) + _dot(self.imag, self.imag),
            1 << (2 * self.bits),
        )

    def squared_error(self, target: _WaveColumn, /) -> Fraction:
        return self.combine(target, sign=-1).squared()

    def moduli(self, *, endpoint: int) -> _WaveColumn:
        # The root grid is homogeneous under multiplication by a power of two.
        roots = tuple(
            _root(Fraction(a * a + b * b))[endpoint]
            for a, b in zip(self.real, self.imag, strict=True)
        )
        shift = max(x.denominator.bit_length() for x in roots) - 1
        return _WaveColumn(
            tuple(
                x.numerator << (shift + 1 - x.denominator.bit_length()) for x in roots
            ),
            (0,) * len(roots),
            self.bits + shift,
        )


type _Rows = tuple[_WaveColumn, ...]


def _common_grid(rows: _Rows, /) -> _Rows:
    bits = max(row.bits for row in rows)
    return tuple(row.aligned(bits) for row in rows)


def _transpose(rows: _Rows, /, *, conjugate: bool = False) -> _Rows:
    real = zip(*(row.real for row in rows), strict=True)
    imag = zip(*(row.imag for row in rows), strict=True)
    return tuple(
        _WaveColumn(a, tuple(-x for x in b) if conjugate else b, rows[0].bits)
        for a, b in zip(real, imag, strict=True)
    )


def _product(rows: _Rows, column: _WaveColumn, /) -> _WaveColumn:
    """Apply common-grid rows without rounding any channel or site subtotal."""
    c, d = column.real, column.imag
    real: list[int] = []
    imag: list[int] = []
    for row in rows:
        a, b = row.real, row.imag
        real.append(_dot(a, c) - _dot(b, d))
        imag.append(_dot(a, d) + _dot(b, c))
    return _WaveColumn(tuple(real), tuple(imag), rows[0].bits + column.bits)


@dataclass(frozen=True, slots=True)
class _SiteExpansion:
    """B and real block-diagonal Q, assembled only from the original observations."""

    projectors: _Rows
    weights: _Rows
    norm_bound: Fraction

    @classmethod
    def assemble(
        cls, *, sites: tuple[QeUltrasoftSiteFactors, ...], order: tuple[int, ...]
    ) -> _SiteExpansion:
        beta = np.column_stack([s.projectors.magnitude for s in sites])[list(order)]
        rows = _common_grid(tuple(_WaveColumn.from_values(row) for row in beta))
        channels = _transpose(rows)
        count = len(channels)
        weights = np.zeros((count, count), dtype=np.complex128)
        start = 0
        bound = _ZERO
        for site in sites:
            stop = start + len(site.projector_channels)
            q = site.augmentation.magnitude
            weights[start:stop, start:stop] = q
            row_sum = max(
                sum((abs(Fraction(float(x))) for x in row), _ZERO) for row in q.real
            )
            bound += row_sum * sum(
                (col.squared() for col in channels[start:stop]), _ZERO
            )
            start = stop
        return cls(
            rows,
            _common_grid(tuple(_WaveColumn.from_values(row) for row in weights)),
            bound,
        )

    def contraction(self, *, endpoint: int | None = None) -> _ProjectorAction:
        beta, q = self.projectors, self.weights
        if endpoint is not None:
            beta = _common_grid(tuple(row.moduli(endpoint=endpoint) for row in beta))
            q = tuple(
                _WaveColumn(tuple(map(abs, row.real)), row.imag, row.bits) for row in q
            )
        # Q is real symmetric. Applying its rows to each transposed beta row
        # constructs U=BQ, or its nonnegative majorant for a scale endpoint.
        weighted = tuple(_product(q, row) for row in beta)
        return _ProjectorAction(beta, _transpose(weighted, conjugate=True), weighted)


@dataclass(frozen=True, slots=True)
class _ProjectorAction:
    projectors: _Rows
    adjoint: _Rows
    weighted: _Rows

    def correction(
        self, *, probe: _WaveColumn, coordinate: int | None = None
    ) -> _WaveColumn:
        if coordinate is None:
            amplitudes = _product(self.adjoint, probe)
        else:
            row = self.weighted[coordinate]
            amplitudes = _WaveColumn(row.real, tuple(-b for b in row.imag), row.bits)
        return _product(self.projectors, amplitudes)
