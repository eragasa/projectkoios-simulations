"""Point-wide checks on complete synthetic overlap schedules in saved order."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import chain

from ._adjudication import (
    _DELTA,
    _ZERO,
    _ActionColumns,
    _Block,
    _Check,
    _Column,
    _difference,
    _inner,
    _OverlapOracle,
    _squared,
    _sum_limit,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class _PointChecks:
    """Use only the coordinate sweep to estimate whole-basis column errors."""

    oracle: _OverlapOracle
    blocks: tuple[_ActionColumns, ...]
    lower_bound: Fraction

    def _gram(self, *, action: _Block) -> Fraction:
        square = _ZERO
        for i, x in enumerate(self.blocks[0].probes):
            for j, y in enumerate(action):
                real, imag = _inner(x, y)
                square += (real - int(i == j)) ** 2 + imag**2
        return square

    def _outside(self, *, probe: _Column, orthogonal: list[_Column]) -> _Column:
        # Exact Euclidean projection onto the complement of unnormalized columns.
        residual = probe
        for basis in orthogonal:
            a, b = _inner(basis, residual)
            norm = _squared(basis)
            projection = tuple(
                ((a * r - b * s) / norm, (b * r + a * s) / norm) for r, s in basis
            )
            residual = _difference(residual, projection)
        return residual

    def _rotation(
        self, *, label: str, original: _Block, rotated: _Block
    ) -> list[_Check]:
        expected = (
            tuple((-b, a) for a, b in original[1]),
            tuple((b, -a) for a, b in original[0]),
            *original[2:],
        )
        checks: list[_Check] = []
        error = limit = _ZERO
        for j, (col, target) in enumerate(zip(rotated, expected, strict=True), 1):
            square = _squared(_difference(col, target))
            bound = 16 * _DELTA**2 * _squared(target)
            checks.append(
                _Check(
                    subject=label + " rotation",
                    block=len(self.blocks),
                    column=j,
                    squared_value=square,
                    squared_limits=(bound, bound),
                )
            )
            error += square
            limit += bound
        checks.append(
            _Check(
                subject=label + " rotation",
                block=len(self.blocks),
                squared_value=error,
                squared_limits=(limit, limit),
            )
        )
        return checks

    def _coordinate_check(
        self, *, label: str, observed: _Block, exact: _Block
    ) -> tuple[_Check, Fraction]:
        discrepancy = sum(
            (
                _squared(_difference(col, target))
                for col, target in zip(observed, exact, strict=True)
            ),
            _ZERO,
        )
        defect = _ZERO
        for i, col in enumerate(observed):
            for j, (a, b) in enumerate(col):
                c, d = observed[j][i]
                defect += (a - c) ** 2 + (b + d) ** 2
        bound = 4 * discrepancy
        return _Check(
            subject=label + " Hermiticity",
            squared_value=defect,
            squared_limits=(bound, bound),
        ), discrepancy

    def execute(self) -> tuple[_Check, ...]:
        frame = self.blocks[0].probes
        coordinates = tuple(chain.from_iterable(b.probes for b in self.blocks[4:-1]))
        exact_c = tuple(self.oracle.correction(probe=x) for x in coordinates)
        exact_y = tuple(
            tuple((a + int(i == j), b) for i, (a, b) in enumerate(col))
            for j, col in enumerate(exact_c)
        )
        saved_y = tuple(
            tuple(
                (a + r, b + s)
                for (a, b), (r, s) in zip(
                    x, self.oracle.correction(probe=x), strict=True
                )
            )
            for x in frame
        )
        saved_norm = sum(map(_squared, frame), _ZERO)
        defect = self._gram(action=saved_y)
        gram_limit = Fraction(1, 2**48)
        checks: list[_Check] = []
        largest = _ZERO
        for name, full, correction in (
            (
                "candidate",
                tuple(b.candidate_full for b in self.blocks),
                tuple(b.candidate_correction for b in self.blocks),
            ),
            (
                "reference",
                tuple(b.reference_full for b in self.blocks),
                tuple(b.reference_correction for b in self.blocks),
            ),
        ):
            observed_c = tuple(chain.from_iterable(correction[4:-1]))
            observed_y = tuple(chain.from_iterable(full[4:-1]))
            for role, series in (("full", full), ("correction", correction)):
                checks.extend(
                    self._rotation(
                        label=name + " " + role, original=series[0], rotated=series[-1]
                    )
                )
            c_check, dc = self._coordinate_check(
                label=name + " correction", observed=observed_c, exact=exact_c
            )
            y_check, dy = self._coordinate_check(
                label=name + " full", observed=observed_y, exact=exact_y
            )
            checks.extend((c_check, y_check))
            largest = max(largest, dc, dy)
            error = sum(
                (
                    _squared(_difference(col, target))
                    for col, target in zip(full[0], saved_y, strict=True)
                ),
                _ZERO,
            )
            # Enclose the squared propagated Gram defect, not just its cross term.
            low, high = _sum_limit(defect, saved_norm * error)
            checks.append(
                _Check(
                    subject=name + " Gram propagation",
                    squared_value=low,
                    squared_value_upper=high,
                    squared_limits=(gram_limit, gram_limit),
                )
            )
            checks.append(
                _Check(
                    subject=name + " Gram defect",
                    squared_value=self._gram(action=full[0]),
                    squared_limits=(gram_limit, gram_limit),
                )
            )
            for j, (x, direct) in enumerate(
                zip(self.blocks[2].probes, correction[2], strict=True)
            ):
                # x = e_1 + i e_n or e_2 - i e_(n-1).
                sign = 1 - 2 * j
                image = tuple(
                    (a - sign * d, b + sign * c)
                    for (a, b), (c, d) in zip(
                        observed_c[j], observed_c[-1 - j], strict=True
                    )
                )
                err = _squared(_difference(direct, self.oracle.correction(probe=x)))
                checks.append(
                    _Check(
                        subject=name + " coordinate consistency",
                        block=3,
                        column=j + 1,
                        squared_value=_squared(_difference(direct, image)),
                        squared_limits=_sum_limit(err, dc * _squared(x)),
                    )
                )
        checks.append(
            _Check(
                subject="positive margin",
                squared_value=self.lower_bound**2,
                squared_limits=(4 * largest, 4 * largest),
                require_above=True,
            )
        )
        orthogonal: list[_Column] = []
        for col in frame:
            basis = self._outside(probe=col, orthogonal=orthogonal)
            if not _squared(basis):
                raise ValueError("dependent saved frame; probe coverage unavailable")
            orthogonal.append(basis)
        for j, x in enumerate(self.blocks[2].probes, 1):
            z = self._outside(probe=x, orthogonal=orthogonal)
            minimum = _squared(x) / 2**16
            checks.append(
                _Check(
                    subject="outside saved span",
                    block=3,
                    column=j,
                    squared_value=_squared(z),
                    squared_limits=(minimum, minimum),
                    require_above=True,
                )
            )
            for label, probe in (("direct signal", x), ("outside signal", z)):
                floor = 128**2 * largest * _squared(probe)
                checks.append(
                    _Check(
                        subject=label,
                        block=3,
                        column=j,
                        squared_value=_squared(self.oracle.correction(probe=probe)),
                        squared_limits=(floor, floor),
                        require_above=True,
                    )
                )
        return tuple(checks)
