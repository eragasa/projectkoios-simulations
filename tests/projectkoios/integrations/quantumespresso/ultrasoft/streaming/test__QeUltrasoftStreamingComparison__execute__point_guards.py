"""Regression tests for whole-point evidence and incomplete streams."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftProbeObservations,
)
from projectkoios.integrations.quantumespresso.ultrasoft.streaming import (
    QeUltrasoftStreamingComparison,
)
from projectkoios.numerics.numpy.typing import Complex128Array
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftStreamingComparison:
    @pytest.mark.parametrize(
        "rows", [33, 64, 65], ids=["one-column-tail", "four-tiles", "fifth-tile"]
    )
    def test__QeUltrasoftStreamingComparison__execute__one_pass(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        monkeypatch: pytest.MonkeyPatch,
        rows: int,
    ) -> None:
        def once() -> Iterator[QeUltrasoftProbeObservations]:
            yield from observations

        monkeypatch.delattr(np, "eye")
        monkeypatch.delattr(type(streaming.candidate_overlap), "execute")
        result = streaming.execute(saved_bands=frame, observations=once())
        assert (result.source_id, result.point_index, result.outcome) == (
            "synthetic-stream",
            2,
            "pass",
        )
        assert len(result.checks) == 12 * (rows + 8 + len(observations)) + 31
        for field in ("squared_value", "squared_value_upper"):
            with pytest.raises(FrozenInstanceError):
                setattr(result.checks[-1], field, Fraction(42))

    @pytest.mark.parametrize("rows", [33], ids=["one-column-tail"])
    def test__QeUltrasoftStreamingComparison__execute__last_coordinate(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        tail = observations[-2]
        c = tail.candidate.correction
        values = c.magnitude.copy()
        values[4, 0] += 0.5
        fault = replace(
            tail,
            candidate=replace(tail.candidate, correction=replace(c, magnitude=values)),
        )
        result = streaming.execute(
            saved_bands=frame,
            observations=(*observations[:-2], fault, observations[-1]),
        )
        margin = next(c for c in result.checks if c.subject == "positive margin")
        assert margin.squared_value == margin.squared_limits[0] == 1
        assert margin.outcome == result.outcome == "fail"
        paired = next(
            c
            for c in result.checks
            if c.subject == "candidate coordinate consistency" and c.column == 1
        )
        assert paired.squared_value == Fraction(1, 4)
        assert paired.squared_limits == (Fraction(1, 2), Fraction(1, 2))
        assert paired.outcome == "pass"

    @pytest.mark.parametrize(
        ("fault", "reason"),
        [
            ("short", "incomplete"),
            ("long", "extra"),
            ("trailing-none", "extra"),
            ("reordered", "schedule"),
            ("signed-zero", "probe bytes"),
            ("repeat", "repeated"),
            ("point", "point"),
        ],
        ids=[
            "truncated",
            "surplus",
            "invalid-tail",
            "wrong-block",
            "negative-zero",
            "changed-response",
            "wrong-point",
        ],
    )
    def test__QeUltrasoftStreamingComparison__execute__reject_malformed_stream(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        fault: str,
        reason: str,
    ) -> None:
        blocks = list(observations)
        repeat = blocks[3]
        candidate = repeat.candidate
        if fault == "short":
            blocks.pop()
        elif fault == "long":
            blocks.append(repeat)
        elif fault == "trailing-none":
            # No sentinel value in the payload can stand in for exhaustion.
            with pytest.raises(ValueError, match=reason):
                streaming.execute(saved_bands=frame, observations=iter((*blocks, None)))  # type: ignore[arg-type]
            return
        elif fault == "reordered":
            blocks[-2], blocks[-1] = blocks[-1], blocks[-2]
        elif fault == "point":
            blocks[3] = replace(
                repeat,
                candidate=replace(
                    candidate, basis=replace(candidate.basis, point_index=99)
                ),
            )
        elif fault == "signed-zero":
            x = candidate.probes.magnitude.copy()
            x.imag[0, 0] = -0.0
            blocks[3] = replace(
                repeat,
                candidate=replace(
                    candidate, probes=replace(candidate.probes, magnitude=x)
                ),
            )
        else:
            y = candidate.full.magnitude.copy()
            y[0, 0] += 1
            blocks[3] = replace(
                repeat,
                candidate=replace(candidate, full=replace(candidate.full, magnitude=y)),
            )
        with pytest.raises(ValueError, match=reason):
            streaming.execute(saved_bands=frame, observations=iter(blocks))

    def test__QeUltrasoftStreamingComparison__execute__interrupted_source(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        def interrupted() -> Iterator[QeUltrasoftProbeObservations]:
            yield from observations
            raise OSError("unverified trailer")

        with pytest.raises(OSError, match="unverified trailer"):
            streaming.execute(saved_bands=frame, observations=interrupted())

    @pytest.mark.parametrize(
        "frame",
        [
            ComplexMatrixQuantity(
                magnitude=np.eye(8, dtype=np.complex128)[:, 2:4], unit=Unitless()
            ),
            ComplexMatrixQuantity(
                magnitude=np.eye(8, dtype=np.complex128)[:, [2, 2]] / 2, unit=Unitless()
            ),
        ],
        ids=["euclidean-only", "dependent"],
    )
    def test__QeUltrasoftStreamingComparison__execute__require_metric_gram(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delattr(np.linalg, "solve")
        result = streaming.execute(saved_bands=frame, observations=observations)
        failures = [c for c in result.checks if c.outcome == "fail"]
        expected = 18 if frame.magnitude[2, 0] == 1 else 2
        assert len(failures) == 4
        assert all(
            "Gram" in c.subject and c.squared_value == expected for c in failures
        )
        # Both paired probes remain bright (3 times a vector of squared norm 2).
        signals = [c for c in result.checks if c.subject == "direct signal"]
        assert [c.column for c in signals] == [1, 2]
        assert all(c.squared_value == 18 and c.outcome == "pass" for c in signals)
        assert not any(
            c.subject in ("outside saved span", "outside signal") for c in result.checks
        )

    @pytest.mark.parametrize(
        "fault", ["poor", "unavailable"], ids=["bad-coefficients", "floating-breakdown"]
    )
    def test__QeUltrasoftStreamingComparison__execute__unresolved_projection(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        monkeypatch: pytest.MonkeyPatch,
        fault: str,
    ) -> None:
        def unreliable(
            matrix: Complex128Array, rhs: Complex128Array
        ) -> Complex128Array:
            if fault == "unavailable":
                raise np.linalg.LinAlgError("no approximate solve")
            return np.full_like(rhs, 8 + 4j)

        monkeypatch.setattr(np.linalg, "solve", unreliable)
        result = streaming.execute(saved_bands=frame, observations=observations)
        assert result.outcome == "unresolved"
        first = next(
            c
            for c in result.checks
            if c.subject == "outside saved span" and c.column == 1
        )
        assert first.squared_value == 0 and first.outcome == "unresolved"
        assert (
            first.squared_value_upper is not None
            and first.squared_value_upper >= Fraction(10, 7)
        )

    def test__QeUltrasoftStreamingComparison__execute__rotation_independent_of_gram(
        self,
        *,
        streaming: QeUltrasoftStreamingComparison,
        frame: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        rotation = observations[-1]
        stale = replace(
            rotation,
            candidate=replace(rotation.candidate, full=observations[0].candidate.full),
        )
        result = streaming.execute(
            saved_bands=frame, observations=(*observations[:-1], stale)
        )
        errors = [
            c.squared_value
            for c in result.checks
            if c.subject == "candidate full rotation"
        ]
        # The two disjoint full images have squared norms 13/4 and 4.
        assert errors == [Fraction(29, 4), Fraction(29, 4), Fraction(29, 2)]
        assert all(c.outcome == "pass" for c in result.checks if "Gram" in c.subject)
        assert result.outcome == "fail"
