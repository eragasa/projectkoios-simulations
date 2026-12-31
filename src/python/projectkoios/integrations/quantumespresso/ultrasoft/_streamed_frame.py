"""Saved-frame and outside-span checks with an independently bounded solve."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from projectkoios.numerics.numpy.typing import Complex128Array

from ._adjudication import _ZERO, _Bounds, _Check, _root, _sum_limit
from ._contractions import (
    _common_grid,
    _product,
    _ProjectorAction,
    _Rows,
    _transpose,
    _WaveColumn,
)
from ._streamed_actions import _ProbeColumn

_GRAM_LIMIT = Fraction(1, 2**24)


def _gram_defect(adjoint: _Rows, columns: _Rows, /) -> Fraction:
    defect = _ZERO
    for j, col in enumerate(columns):
        image = _product(adjoint, col)
        # ||v-e_j||^2 with exact diagonal subtraction.
        defect += image.squared() + 1 - Fraction(2 * image.real[j], 1 << image.bits)
    return defect


def _enclose_norm(square: Fraction, radius_squared: Fraction, /) -> _Bounds:
    """Squared triangle bounds, clipping before squaring the lower endpoint."""
    cross = 2 * _root(square * radius_squared)[1]
    total = square + radius_squared
    lower = max(_ZERO, total - cross) if square > radius_squared else _ZERO
    return lower, total + cross


@dataclass(frozen=True, slots=True, kw_only=True)
class _SavedFrame:
    columns: tuple[_ProbeColumn, ...]
    action: _ProjectorAction
    norm_bound: Fraction

    def checks(
        self,
        *,
        saved: Complex128Array,
        pair: tuple[_ProbeColumn, ...],
        largest_squared_error: Fraction,
    ) -> list[_Check]:
        frame = _common_grid(tuple(c.probe for c in self.columns))
        adjoint = tuple(
            _WaveColumn(c.real, tuple(-v for v in c.imag), c.bits) for c in frame
        )
        norm = sum((x.squared() for x in frame), _ZERO)
        exact = tuple(c.target.full for c in self.columns)
        defect = _gram_defect(adjoint, exact)
        limits = (_GRAM_LIMIT**2, _GRAM_LIMIT**2)
        results: list[_Check] = []
        for name, observed in (
            ("candidate", tuple(c.candidate.full for c in self.columns)),
            ("reference", tuple(c.reference.full for c in self.columns)),
        ):
            error = sum(
                (y.squared_error(t) for y, t in zip(observed, exact, strict=True)),
                _ZERO,
            )
            low, high = _sum_limit(defect, norm * error)
            results.append(
                _Check(
                    subject=name + " Gram propagation",
                    squared_value=low,
                    squared_value_upper=high,
                    squared_limits=limits,
                )
            )
            results.append(
                _Check(
                    subject=name + " Gram defect",
                    squared_value=_gram_defect(adjoint, observed),
                    squared_limits=limits,
                )
            )
        # Direct signals need no frame projection, even on a failed Gram test.
        floor = 128**2 * largest_squared_error
        for j, col in enumerate(pair, 1):
            direct = col.target.correction.squared()
            threshold = floor * col.probe.squared()
            results.append(
                _Check(
                    subject="direct signal",
                    block=3,
                    column=j,
                    squared_value=direct,
                    squared_value_upper=direct,
                    squared_limits=(threshold, threshold),
                    require_above=True,
                )
            )
        # A failed represented Gram prerequisite already forces failure. Do not
        # invert an unverified frame, or issue a dependent coverage verdict.
        if defect > _GRAM_LIMIT**2:
            return results
        weights = self._tentative_weights(saved=saved)
        rows = _transpose(frame)
        for j, col in enumerate(pair):
            x = col.probe
            z = x.combine(_product(rows, weights[j]), sign=-1) if weights else x
            # h = Psi^dagger z_hat; the solve is not trusted, even when finite.
            residual = _product(adjoint, z).squared()
            # H = Psi^dagger Psi >= (1-g)/(1+K) I. Hence the squared
            # projection error h^dagger H^-1 h is at most the following.
            radius_squared = residual * (1 + self.norm_bound) / (1 - _GRAM_LIMIT)
            outside = _enclose_norm(z.squared(), radius_squared)
            signal = _enclose_norm(
                self.action.correction(probe=z).squared(),
                radius_squared * self.norm_bound**2,
            )
            minimum = x.squared() / 2**16
            for label, bounds, thresholds in (
                ("outside saved span", outside, (minimum, minimum)),
                ("outside signal", signal, (floor * outside[0], floor * outside[1])),
            ):
                results.append(
                    _Check(
                        subject=label,
                        block=3,
                        column=j + 1,
                        squared_value=bounds[0],
                        squared_value_upper=bounds[1],
                        squared_limits=thresholds,
                        require_above=True,
                    )
                )
        return results

    def _tentative_weights(self, *, saved: Complex128Array) -> _Rows:
        """If floating arithmetic breaks down use t=0 and bound its residual too."""
        try:
            with np.errstate(all="raise"):
                adjoint = saved.conj().T
                rhs = np.column_stack(
                    (
                        adjoint[:, 0] + 1j * adjoint[:, -1],
                        adjoint[:, 1] - 1j * adjoint[:, -2],
                    )
                )
                weights = np.linalg.solve(adjoint @ saved, rhs)
        except FloatingPointError, np.linalg.LinAlgError:
            return ()
        if not np.isfinite(weights).all():
            return ()
        return tuple(_WaveColumn.from_values(v) for v in weights.T)
