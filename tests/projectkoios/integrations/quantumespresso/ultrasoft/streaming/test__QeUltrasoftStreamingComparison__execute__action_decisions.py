"""Compare streamed decision boundaries with the scalar dense expansion."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from math import ulp

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftProbeObservations,
    QeUltrasoftReferenceComparison,
)
from projectkoios.integrations.quantumespresso.ultrasoft.streaming import (
    QeUltrasoftStreamingComparison,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftStreamingComparison:
    @pytest.mark.parametrize(
        "rows", [8, 17, 32], ids=["small", "short-tail", "two-tiles"]
    )
    def test__QeUltrasoftStreamingComparison__execute__dense_agreement(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        dense: QeUltrasoftReferenceComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        expected = dense.execute(saved_bands=frame, observations=observations)
        result = streaming.execute(saved_bands=frame, observations=iter(observations))
        assert expected.outcome == result.outcome == "pass"
        assert len(result.checks) == len(expected.checks)
        # For e4, C = 3 e4; this diagnostic is the stricter shortcut,
        # not the full 9/2**78 scale limit from the dense oracle.
        screen = next(
            c
            for c in result.checks
            if c.block == 5
            and c.column == 4
            and c.subject == "candidate correction scale screen"
        )
        assert screen.squared_limits == (Fraction(9, 2**80),) * 2
        oracle = {(c.block, c.column, c.subject): c for c in expected.checks}
        for check in result.checks:
            subject = check.subject.removesuffix(" screen").removesuffix(" bound")
            other = oracle[check.block, check.column, subject]
            assert check.outcome == other.outcome
            upper = (
                check.squared_value_upper
                if check.squared_value_upper is not None
                else check.squared_value
            )
            assert check.squared_value <= other.squared_value <= upper
            if not check.subject.endswith(" screen"):
                assert check.squared_limits[0] <= other.squared_limits[0]
                assert other.squared_limits[1] <= check.squared_limits[1]
        # The first column has Euclidean norm squared 7/16 and inner
        # product 1/2 with the first probe. Its exact projection uses 8/7.
        coverage = {
            c.subject: c for c in result.checks if c.column == 1 and c.block == 3
        }
        for name, square in (
            ("outside saved span", Fraction(10, 7)),
            ("outside signal", Fraction(486, 49)),
        ):
            check = coverage[name]
            assert check.squared_value_upper is not None
            assert check.squared_value <= square <= check.squared_value_upper
            assert check.squared_value_upper - check.squared_value < Fraction(1, 2**40)

    @pytest.mark.parametrize("above", [False, True], ids=["equality", "next-float"])
    def test__QeUltrasoftStreamingComparison__execute__screen_transition(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        above: bool,
    ) -> None:
        """An off-axis perturbation avoids rounding the tiny increment into 3."""
        tile = observations[4]
        correction = tile.candidate.correction
        values = correction.magnitude.copy()
        error = 3 * 2.0**-40
        if above:
            error += ulp(error)
        values[0, 3] = error
        altered = replace(
            tile,
            candidate=replace(
                tile.candidate, correction=replace(correction, magnitude=values)
            ),
        )
        result = streaming.execute(
            saved_bands=frame,
            observations=(*observations[:4], altered, *observations[5:]),
        )
        assert result.outcome == "pass"
        scales = [c for c in result.checks if c.block == 5 and " scale" in c.subject]
        assert len(scales) == 4 * (1 + values.shape[1])
        assert all(c.subject.endswith(" screen") != above for c in scales)
        target = next(
            c
            for c in scales
            if c.column == 4 and c.subject.startswith("candidate correction")
        )
        assert target.squared_value == Fraction(error) ** 2
        assert target.squared_limits == (Fraction(9, 2 ** (78 if above else 80)),) * 2

    @pytest.mark.parametrize(
        ("index", "multiple", "outcome"),
        [(3, 1.0, "pass"), (3, 1.25, "fail"), (2, 1.0, "unresolved")],
        ids=["rational-equality", "above-limit", "enclosed-equality"],
    )
    def test__QeUltrasoftStreamingComparison__execute__exact_fallback(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        dense: QeUltrasoftReferenceComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        index: int,
        multiple: float,
        outcome: str,
    ) -> None:
        tile = observations[4]
        correction = tile.candidate.correction
        values = correction.magnitude.copy()
        values[index, index] += 3 * multiple * 2.0**-39
        changed = replace(
            tile,
            candidate=replace(
                tile.candidate, correction=replace(correction, magnitude=values)
            ),
        )
        blocks = (*observations[:4], changed, observations[-1])
        result = streaming.execute(saved_bands=frame, observations=iter(blocks))
        expected = dense.execute(saved_bands=frame, observations=blocks)
        assert result.outcome == expected.outcome == outcome
        actual = [c for c in result.checks if c.block == 5]
        assert actual == [c for c in expected.checks if c.block == 5]
        scales = {
            c.column: c for c in actual if c.subject == "candidate correction scale"
        }
        assert (
            scales[index + 1].squared_value
            == Fraction(9, 2**78) * Fraction(multiple) ** 2
        )
        assert scales[index + 1].outcome == outcome
        assert scales[None].outcome == "pass"
        assert not any(c.subject.endswith(" screen") for c in actual)

    @pytest.mark.parametrize(
        "weight", [2.0**-600, ulp(0.0)], ids=["tiny", "least-subnormal"]
    )
    @pytest.mark.parametrize(
        "frame",
        [
            ComplexMatrixQuantity(
                magnitude=np.eye(8, dtype=np.complex128)[:, 2:4] / 2, unit=Unitless()
            )
        ],
        ids=["independent-of-weight"],
    )
    def test__QeUltrasoftStreamingComparison__execute__shared_omission(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        dense: QeUltrasoftReferenceComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        weight: float,
    ) -> None:
        pair = observations[2]
        c = pair.candidate.correction
        missing = replace(c, magnitude=np.zeros_like(c.magnitude))
        fault = replace(
            pair,
            candidate=replace(pair.candidate, correction=missing),
            instrumented=replace(pair.instrumented, correction=missing),
        )
        blocks = (*observations[:2], fault, *observations[3:])
        result = streaming.execute(saved_bands=frame, observations=iter(blocks))
        expected = dense.execute(saved_bands=frame, observations=blocks)
        assert result.outcome == expected.outcome == "fail"
        assert [
            c for c in result.checks if c.block == 3 and c.subject.endswith(" scale")
        ] == [
            c for c in expected.checks if c.block == 3 and c.subject.endswith(" scale")
        ]
        labels = {c.subject: c for c in result.checks if c.block == 3 and c.column == 1}
        assert labels["direct correction"].squared_value == 0
        for name in ("candidate", "reference"):
            failure = labels[name + " correction relative"]
            assert failure.squared_value == 8 * Fraction(weight) ** 2
            assert failure.outcome == "fail"

    def test__QeUltrasoftStreamingComparison__execute__extreme_observation(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        tile = observations[4]
        c = tile.candidate.correction
        huge = float(np.finfo(np.float64).max)
        values = c.magnitude.copy()
        values[4, 4] = complex(huge, ulp(0.0))
        fault = replace(
            tile,
            candidate=replace(tile.candidate, correction=replace(c, magnitude=values)),
        )
        result = streaming.execute(
            saved_bands=frame, observations=(*observations[:4], fault, observations[-1])
        )
        check = next(
            c
            for c in result.checks
            if c.block == 5
            and c.column == 5
            and c.subject == "candidate correction relative"
        )
        assert check.squared_limits == (Fraction(0), Fraction(0))
        assert check.squared_value == Fraction(huge) ** 2 + Fraction(ulp(0.0)) ** 2
        assert check.outcome == result.outcome == "fail"
