"""One-pass comparison of complete synthetic scalar ultrasoft response schedules."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from typing import ClassVar

from projectkoios.physkit.units import ComplexMatrixQuantity

from ._adjudication import _DELTA, _ZERO, _Check, _sum_limit
from ._contractions import _Rows, _SiteExpansion
from ._streamed_actions import _ProbeColumn, _TileComparison
from ._streamed_frame import _SavedFrame
from .comparison import (
    QeUltrasoftProbeObservations,
    _PointAssociation,
    _PointComparison,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class _CoordinateSweep:
    """Four squared error sums and only the end columns needed by the pair."""

    candidate_full: Fraction = _ZERO
    candidate_correction: Fraction = _ZERO
    reference_full: Fraction = _ZERO
    reference_correction: Fraction = _ZERO

    @property
    def largest_squared_error(self) -> Fraction:
        return max(
            self.candidate_full,
            self.candidate_correction,
            self.reference_full,
            self.reference_correction,
        )

    def checks(
        self,
        *,
        edge: dict[int, _ProbeColumn],
        pair: tuple[_ProbeColumn, ...],
        rows: int,
        lower_bound: Fraction,
    ) -> list[_Check]:
        results: list[_Check] = []
        for name, dy, dc in (
            ("candidate", self.candidate_full, self.candidate_correction),
            ("reference", self.reference_full, self.reference_correction),
        ):
            for role, square in (("correction", dc), ("full", dy)):
                # Both represented targets are Hermitian. Bound skew by twice
                # the corresponding coordinate error without storing a square.
                results.append(
                    _Check(
                        subject=f"{name} {role} Hermiticity bound",
                        squared_value=_ZERO,
                        squared_value_upper=4 * square,
                        squared_limits=(4 * square, 4 * square),
                    )
                )
            for j, col in enumerate(pair):
                first, last = edge[j], edge[rows - 1 - j]
                a, b, direct = (
                    (first.candidate, last.candidate, col.candidate)
                    if name == "candidate"
                    else (first.reference, last.reference, col.reference)
                )
                image = a.correction.combine(b.correction.phased(sign=1 - 2 * j))
                error = direct.correction.squared_error(col.target.correction)
                results.append(
                    _Check(
                        subject=name + " coordinate consistency",
                        block=3,
                        column=j + 1,
                        squared_value=direct.correction.squared_error(image),
                        squared_limits=_sum_limit(error, dc * col.probe.squared()),
                    )
                )
        results.append(
            _Check(
                subject="positive margin",
                squared_value=lower_bound**2,
                squared_limits=(
                    4 * self.largest_squared_error,
                    4 * self.largest_squared_error,
                ),
                require_above=True,
            )
        )
        return results


def _rotation(*, label: str, block: int, saved: _Rows, rotated: _Rows) -> list[_Check]:
    expected = (saved[1].phased(sign=1), saved[0].phased(sign=-1), *saved[2:])
    results: list[_Check] = []
    total = limit = _ZERO
    for j, (observed, target) in enumerate(zip(rotated, expected, strict=True), 1):
        error = observed.squared_error(target)
        threshold = 16 * _DELTA**2 * target.squared()
        results.append(
            _Check(
                subject=label + " rotation",
                block=block,
                column=j,
                squared_value=error,
                squared_limits=(threshold, threshold),
            )
        )
        total += error
        limit += threshold
    results.append(
        _Check(
            subject=label + " rotation",
            block=block,
            squared_value=total,
            squared_limits=(limit, limit),
        )
    )
    return results


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class QeUltrasoftStreamingComparison(_PointAssociation):
    """Compare one synthetic point of 4–2,048 packed rows without dense expansion.

    Parameters
    ----------
    candidate_overlap
        Positive supplied-factor action in saved order. Never called for outputs.
    original_sites, instrumented_sites
        Matching reference-order tuples of one or two sites with 1–18 channels
        each. Real Hermitian augmentation and unitless finite complex128 factors.
    global_indices
        Distinct positive int64 indices in reference order. Ranks must reproduce
        the independent Miller join. Not a native file or build attestation.
    """

    _row_limit: ClassVar[int] = 2048

    def execute(
        self,
        *,
        saved_bands: ComplexMatrixQuantity,
        observations: Iterable[QeUltrasoftProbeObservations],
    ) -> _PointComparison:
        """Consume one exact schedule and return immutable squared diagnostics.

        Supply a unitless complex128 frame of 2–20 columns, fewer than rows,
        and an iterable in the small comparator's order, including all coordinate
        blocks of width 16 (last possibly short). No partial pass on stream
        errors. Action sums use arbitrary-size integers. A tentative floating
        solve cannot authorize a pass without an independent residual bound;
        inconclusive enclosures give unresolved unless another check fails.
        """
        rows = len(self._order)
        order = list(self._order)
        last = 5 + (rows + 15) // 16
        expansion = _SiteExpansion.assemble(
            sites=self.original_sites, order=self._order
        )
        action = expansion.contraction()
        tiles = _TileComparison(expansion=expansion)
        checks: list[_Check] = []
        edge: dict[int, _ProbeColumn] = {}
        frame: tuple[_ProbeColumn, ...] = ()
        pair: tuple[_ProbeColumn, ...] = ()
        sweep = _CoordinateSweep()
        stream = self._verified_blocks(
            saved_bands=saved_bands, observations=observations
        )
        for number, block in enumerate(stream, 1):
            sweeping = 5 <= number < last
            start = 16 * (number - 5)
            columns = tuple(
                _ProbeColumn.observe(
                    block=block,
                    column=j,
                    order=order,
                    action=action,
                    coordinate=start + j if sweeping else None,
                )
                for j in range(block.candidate.probes.magnitude.shape[1])
            )
            errors = tiles.check(block=number, columns=columns, checks=checks)
            if number == 1:
                frame = columns
            elif number == 3:
                pair = columns
            elif sweeping:
                sweep = _CoordinateSweep(
                    candidate_full=sweep.candidate_full + errors.full.candidate,
                    candidate_correction=sweep.candidate_correction
                    + errors.correction.candidate,
                    reference_full=sweep.reference_full + errors.full.reference,
                    reference_correction=sweep.reference_correction
                    + errors.correction.reference,
                )
                for i, column in enumerate(columns, start):
                    if i in (0, 1, rows - 2, rows - 1):
                        edge[i] = column
            elif number == last:
                for name, original, rotated in (
                    (
                        "candidate",
                        tuple(c.candidate for c in frame),
                        tuple(c.candidate for c in columns),
                    ),
                    (
                        "reference",
                        tuple(c.reference for c in frame),
                        tuple(c.reference for c in columns),
                    ),
                ):
                    checks.extend(
                        _rotation(
                            label=name + " full",
                            block=last,
                            saved=tuple(c.full for c in original),
                            rotated=tuple(c.full for c in rotated),
                        )
                    )
                    checks.extend(
                        _rotation(
                            label=name + " correction",
                            block=last,
                            saved=tuple(c.correction for c in original),
                            rotated=tuple(c.correction for c in rotated),
                        )
                    )
        checks.extend(
            sweep.checks(
                edge=edge,
                pair=pair,
                rows=rows,
                lower_bound=Fraction(
                    self.candidate_overlap.positive_lower_bound.magnitude
                ),
            )
        )
        saved = _SavedFrame(
            columns=frame, action=action, norm_bound=expansion.norm_bound
        )
        checks.extend(
            saved.checks(
                saved=saved_bands.magnitude,
                pair=pair,
                largest_squared_error=sweep.largest_squared_error,
            )
        )
        basis = self.candidate_overlap.sites[0].basis
        return _PointComparison(
            source_id=basis.source_id,
            point_index=basis.point_index,
            checks=tuple(checks),
        )
