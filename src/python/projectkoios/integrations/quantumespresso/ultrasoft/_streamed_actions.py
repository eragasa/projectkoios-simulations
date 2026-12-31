"""Column and block decisions for one correlated synthetic probe tile."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from ._adjudication import _ALPHA, _DELTA, _ZERO, _Bounds, _Check, _sum_limit
from ._contractions import _ProjectorAction, _SiteExpansion, _WaveColumn
from .comparison import QeUltrasoftProbeObservations


@dataclass(frozen=True, slots=True)
class _ResponseColumn:
    full: _WaveColumn
    correction: _WaveColumn


@dataclass(frozen=True, slots=True)
class _ProbeColumn:
    probe: _WaveColumn
    target: _ResponseColumn
    candidate: _ResponseColumn
    reference: _ResponseColumn
    coordinate: int | None

    @classmethod
    def observe(
        cls,
        *,
        block: QeUltrasoftProbeObservations,
        column: int,
        order: list[int],
        action: _ProjectorAction,
        coordinate: int | None,
    ) -> _ProbeColumn:
        candidate, reference = block.candidate, block.instrumented
        probe = _WaveColumn.from_values(candidate.probes.magnitude[:, column])
        correction = action.correction(probe=probe, coordinate=coordinate)
        return cls(
            probe,
            _ResponseColumn(probe.combine(correction), correction),
            _ResponseColumn(
                _WaveColumn.from_values(candidate.full.magnitude[:, column]),
                _WaveColumn.from_values(candidate.correction.magnitude[:, column]),
            ),
            _ResponseColumn(
                _WaveColumn.from_values(block.original_full.magnitude[order, column]),
                _WaveColumn.from_values(reference.correction.magnitude[order, column]),
            ),
            coordinate,
        )

    def scale(self, *, endpoints: tuple[_ProjectorAction, ...]) -> _Bounds:
        def square(side: int) -> Fraction:
            probe = (
                self.probe
                if self.coordinate is not None
                else self.probe.moduli(endpoint=side)
            )
            return (
                endpoints[side]
                .correction(probe=probe, coordinate=self.coordinate)
                .squared()
            )

        return square(0), square(1)


@dataclass(frozen=True, slots=True)
class _OutputErrors:
    """Squared target and observed reference norms, and three squared errors."""

    target: Fraction
    candidate: Fraction
    reference: Fraction
    direct: Fraction
    observed_reference: Fraction

    @classmethod
    def measure(
        cls, *, target: _WaveColumn, candidate: _WaveColumn, reference: _WaveColumn
    ) -> _OutputErrors:
        return cls(
            target.squared(),
            candidate.squared_error(target),
            reference.squared_error(target),
            candidate.squared_error(reference),
            reference.squared(),
        )

    @classmethod
    def total(cls, *, errors: tuple[_OutputErrors, ...]) -> _OutputErrors:
        return cls(
            sum((v.target for v in errors), _ZERO),
            sum((v.candidate for v in errors), _ZERO),
            sum((v.reference for v in errors), _ZERO),
            sum((v.direct for v in errors), _ZERO),
            sum((v.observed_reference for v in errors), _ZERO),
        )

    def screened(self) -> bool:
        return max(self.candidate, self.reference) * 2**80 <= self.target


@dataclass(frozen=True, slots=True)
class _ActionErrors:
    """Additive squared norms for one column or a whole block."""

    probe: Fraction
    full: _OutputErrors
    correction: _OutputErrors
    candidate_correction: Fraction
    candidate_consistency: Fraction
    reference_consistency: Fraction

    @classmethod
    def measure(cls, *, column: _ProbeColumn) -> _ActionErrors:
        x, t, c, r = column.probe, column.target, column.candidate, column.reference
        return cls(
            x.squared(),
            _OutputErrors.measure(target=t.full, candidate=c.full, reference=r.full),
            _OutputErrors.measure(
                target=t.correction, candidate=c.correction, reference=r.correction
            ),
            c.correction.squared(),
            c.full.squared_error(x.combine(c.correction)),
            r.full.squared_error(x.combine(r.correction)),
        )

    @classmethod
    def total(cls, *, errors: tuple[_ActionErrors, ...]) -> _ActionErrors:
        return cls(
            sum((v.probe for v in errors), _ZERO),
            _OutputErrors.total(errors=tuple(v.full for v in errors)),
            _OutputErrors.total(errors=tuple(v.correction for v in errors)),
            sum((v.candidate_correction for v in errors), _ZERO),
            sum((v.candidate_consistency for v in errors), _ZERO),
            sum((v.reference_consistency for v in errors), _ZERO),
        )

    def checks(
        self, *, block: int, column: int | None, scale: _Bounds | None
    ) -> list[_Check]:
        results: list[_Check] = []

        def record(name: str, value: Fraction, limits: _Bounds) -> None:
            results.append(
                _Check(
                    subject=name,
                    block=block,
                    column=column,
                    squared_value=value,
                    squared_limits=limits,
                )
            )

        for role, errors in (("full", self.full), ("correction", self.correction)):
            relative = _DELTA**2 * errors.target
            if scale is None:
                # A sufficient limit, never a substitute for a missed test.
                limits = (errors.target / 2**80, errors.target / 2**80)
                suffix = " scale screen"
            else:
                low, high = scale
                if role == "full":
                    low, high = (
                        _sum_limit(self.probe, low)[0],
                        _sum_limit(self.probe, high)[1],
                    )
                limits = (_ALPHA**2 * low, _ALPHA**2 * high)
                suffix = " scale"
            for name, value in (
                ("candidate", errors.candidate),
                ("reference", errors.reference),
            ):
                record(f"{name} {role} relative", value, (relative, relative))
                record(f"{name} {role}" + suffix, value, limits)
            direct = 16 * _DELTA**2 * errors.observed_reference
            record("direct " + role, errors.direct, (direct, direct))
        for name, error, norm in (
            ("candidate", self.candidate_consistency, self.candidate_correction),
            (
                "reference",
                self.reference_consistency,
                self.correction.observed_reference,
            ),
        ):
            low, high = _sum_limit(self.probe, norm)
            record(
                name + " consistency",
                error,
                (16 * _DELTA**2 * low, 16 * _DELTA**2 * high),
            )
        return results


class _TileComparison:
    """Keep the two nonnegative contractions only after a scale screen misses."""

    def __init__(self, *, expansion: _SiteExpansion) -> None:
        self._expansion = expansion
        self._endpoints: tuple[_ProjectorAction, ...] = ()

    def check(
        self, *, block: int, columns: tuple[_ProbeColumn, ...], checks: list[_Check]
    ) -> _ActionErrors:
        errors = tuple(_ActionErrors.measure(column=c) for c in columns)
        total = _ActionErrors.total(errors=errors)
        # A pass for every column implies the block screen by summation.
        scales: tuple[_Bounds, ...] = ()
        combined: _Bounds | None = None
        if any(not e.full.screened() or not e.correction.screened() for e in errors):
            if not self._endpoints:
                self._endpoints = tuple(
                    self._expansion.contraction(endpoint=i) for i in (0, 1)
                )
            scales = tuple(c.scale(endpoints=self._endpoints) for c in columns)
            combined = (
                sum((s[0] for s in scales), _ZERO),
                sum((s[1] for s in scales), _ZERO),
            )
        checks.extend(total.checks(block=block, column=None, scale=combined))
        for i, error in enumerate(errors):
            checks.extend(
                error.checks(
                    block=block, column=i + 1, scale=scales[i] if scales else None
                )
            )
        return total
