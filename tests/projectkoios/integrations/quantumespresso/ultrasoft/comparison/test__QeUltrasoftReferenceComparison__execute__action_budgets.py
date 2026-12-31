"""Verify the synthetic comparison with analytical scalar and complex controls."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from fractions import Fraction

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftProbeObservations,
    QeUltrasoftReferenceComparison,
)
from projectkoios.physkit.units import ComplexMatrixQuantity

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftReferenceComparison:
    """Compare rounded paths separately to the action of represented factors."""

    @pytest.mark.parametrize(
        "rows", [6, 17], ids=["one-sweep-block", "partial-second-block"]
    )
    def test__QeUltrasoftReferenceComparison__execute__complete_schedule(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        rows: int,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Never regenerate already supplied responses by calling the candidate."""
        monkeypatch.delattr(type(comparison.candidate_overlap), "execute")
        monkeypatch.delattr(type(observations[0].candidate), "compare")
        result = comparison.execute(saved_bands=saved_bands, observations=observations)
        assert (result.source_id, result.point_index, result.outcome) == (
            "synthetic",
            3,
            "pass",
        )
        assert all(check.outcome == "pass" for check in result.checks)
        # Twelve action checks per block and per column; twelve rotation,
        # eight coordinate/Gram, four consistency and seven margin/coverage.
        assert len(result.checks) == 12 * (rows + 8 + len(observations)) + 31
        assert (
            sum(
                c.subject == "direct correction" and c.column is not None
                for c in result.checks
            )
            == rows + 8
        )

    def test__QeUltrasoftReferenceComparison__execute__immutable_diagnostics(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """The evidence and its numerical bounds cannot be edited after comparison."""
        result = comparison.execute(saved_bands=saved_bands, observations=observations)
        for field in ("column", "block", "squared_value", "squared_limits"):
            with pytest.raises(FrozenInstanceError):
                setattr(result.checks[0], field, 9)

    def test__QeUltrasoftReferenceComparison__execute__stale_amplitudes(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """Reusing C(e1) on the first complex probe loses half its amplitude."""
        pair = observations[2]
        c = pair.candidate.correction
        values = c.magnitude.copy()
        values[:, 0] = observations[1].candidate.correction.magnitude[:, 0]
        stale = replace(
            pair,
            candidate=replace(
                pair.candidate,
                correction=replace(c, magnitude=values),
                full=replace(c, magnitude=pair.candidate.probes.magnitude + values),
            ),
        )
        result = comparison.execute(
            saved_bands=saved_bands,
            observations=(*observations[:2], stale, *observations[3:]),
        )
        checks = {c.subject: c for c in result.checks if c.block == 3 and c.column == 1}
        assert checks["candidate consistency"].outcome == "pass"
        for name in (
            "direct full",
            "direct correction",
            "candidate correction relative",
        ):
            assert checks[name].squared_value == Fraction(5, 8)
            assert checks[name].outcome == "fail"

    @pytest.mark.parametrize(
        ("multiple", "outcome"),
        [(1.0, "pass"), (1.25, "fail")],
        ids=["at-limit", "above-limit"],
    )
    def test__QeUltrasoftReferenceComparison__execute__column_scale_limit(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        multiple: float,
        outcome: str,
    ) -> None:
        """A small coordinate error can pass the block and relative checks only."""
        sweep = observations[4]
        c = sweep.candidate.correction
        values = c.magnitude.copy()
        # Column e4 has correction and absolute scale both exactly 3.
        values[3, 3] += 3 * multiple * 2.0**-39
        changed = replace(
            sweep,
            candidate=replace(sweep.candidate, correction=replace(c, magnitude=values)),
        )
        result = comparison.execute(
            saved_bands=saved_bands,
            observations=(*observations[:4], changed, observations[-1]),
        )
        checks = {(c.subject, c.column): c for c in result.checks if c.block == 5}
        col = checks["candidate correction scale", 4]
        assert col.squared_limits == (Fraction(9, 2**78),) * 2
        assert col.squared_value == Fraction(9, 2**78) * Fraction(multiple) ** 2
        assert checks["candidate correction scale", None].outcome == "pass"
        assert col.outcome == result.outcome == outcome
        assert checks["candidate correction relative", 4].outcome == "pass"
        assert checks["direct correction", 4].outcome == "pass"

    def test__QeUltrasoftReferenceComparison__execute__unresolved_modulus(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """The enclosure of |1+i| squared straddles two at equality."""
        sweep = observations[4]
        c = sweep.candidate.correction
        values = c.magnitude.copy()
        values[2, 2] += 3 * 2.0**-39
        changed = replace(
            sweep,
            candidate=replace(sweep.candidate, correction=replace(c, magnitude=values)),
        )
        result = comparison.execute(
            saved_bands=saved_bands,
            observations=(*observations[:4], changed, observations[-1]),
        )
        uncertain = [c for c in result.checks if c.outcome == "unresolved"]
        assert result.outcome == "unresolved"
        assert [(c.subject, c.block, c.column) for c in uncertain] == [
            ("candidate correction scale", 5, 3)
        ]
        low, high = uncertain[0].squared_limits
        assert low < Fraction(9, 2**78) < high

    @pytest.mark.parametrize(
        "strength", [2.0**-600], ids=["below-binary64-square-range"]
    )
    def test__QeUltrasoftReferenceComparison__execute__common_missing_signal(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        strength: float,
    ) -> None:
        """Identical omissions in both paths cannot fool the scalar calculation."""
        pair = observations[2]
        c = pair.candidate.correction
        erased = replace(c, magnitude=np.zeros_like(c.magnitude))
        wrong = replace(
            pair,
            candidate=replace(pair.candidate, correction=erased),
            instrumented=replace(pair.instrumented, correction=erased),
        )
        result = comparison.execute(
            saved_bands=saved_bands,
            observations=(*observations[:2], wrong, *observations[3:]),
        )
        checks = {c.subject: c for c in result.checks if c.block == 3 and c.column == 1}
        assert result.outcome == "fail"
        assert checks["direct correction"].squared_value == 0
        assert checks["direct full"].squared_value == 0
        # A(e1+i e6) has coefficients (1,1/2,-i/2,i) times the weight.
        for role in ("candidate", "reference"):
            check = checks[role + " correction relative"]
            assert check.squared_value == Fraction(5, 2) * Fraction(strength) ** 2
            assert check.outcome == "fail"

    @pytest.mark.parametrize("strength", [0.0], ids=["dark-pair"])
    def test__QeUltrasoftReferenceComparison__execute__zero_correction_floor(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """The zero site weight makes the pair dark; no outside signal exists."""
        result = comparison.execute(saved_bands=saved_bands, observations=observations)
        assert result.outcome == "fail"
        assert [c.subject for c in result.checks if c.outcome == "fail"] == [
            "direct signal",
            "outside signal",
        ] * 2
        assert all(
            c.squared_limits == (Fraction(0), Fraction(0))
            for c in result.checks
            if c.block == 3 and c.subject == "direct correction"
        )
