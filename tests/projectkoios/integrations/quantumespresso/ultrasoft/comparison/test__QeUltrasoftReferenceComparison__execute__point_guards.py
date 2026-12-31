"""The saved frame, probe schedule and entire coordinate action must agree."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftProbeObservations,
    QeUltrasoftReferenceComparison,
)
from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftSiteFactors,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftReferenceComparison:
    """Exercise independent controls beyond per-column error tests."""

    @pytest.mark.parametrize(
        ("fault", "reason"),
        [
            ("omitted", "incomplete"),
            ("extra", "extra"),
            ("order", "schedule"),
            ("candidate-repeat", "repeated"),
            ("reference-repeat", "repeated"),
            ("stale-point", "source, point"),
            ("candidate-probe", "probe bytes"),
            ("reference-probe", "probe bytes"),
        ],
    )
    def test__QeUltrasoftReferenceComparison__execute__invalid_evidence(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        fault: str,
        reason: str,
    ) -> None:
        """Missing and mismatched data do not yield partial point verdicts."""
        blocks = list(observations)
        repeat = blocks[3]
        if fault == "omitted":
            del blocks[4]
        elif fault == "extra":
            blocks.append(repeat)
        elif fault == "order":
            blocks[0], blocks[2] = blocks[2], blocks[0]
        elif fault == "stale-point":
            c = repeat.candidate
            blocks[3] = replace(
                repeat, candidate=replace(c, basis=replace(c.basis, point_index=2))
            )
        elif fault.endswith("probe"):
            response = (
                repeat.candidate
                if fault.startswith("candidate")
                else repeat.instrumented
            )
            changed = replace(response.probes, magnitude=-response.probes.magnitude)
            if fault.startswith("candidate"):
                blocks[3] = replace(repeat, candidate=replace(response, probes=changed))
            else:
                blocks[3] = replace(
                    repeat,
                    original_probes=changed,
                    instrumented=replace(response, probes=changed),
                )
        else:
            response = (
                repeat.candidate
                if fault.startswith("candidate")
                else repeat.instrumented
            )
            changed_response = replace(
                response,
                correction=replace(
                    response.correction, magnitude=-response.correction.magnitude
                ),
            )
            if fault.startswith("candidate"):
                blocks[3] = replace(repeat, candidate=changed_response)
            else:
                blocks[3] = replace(repeat, instrumented=changed_response)
        with pytest.raises(ValueError, match=reason):
            comparison.execute(saved_bands=saved_bands, observations=tuple(blocks))

    @pytest.mark.parametrize(
        "saved_bands",
        [
            ComplexMatrixQuantity(
                magnitude=np.eye(6, dtype=np.complex128)[:, 2:4], unit=Unitless()
            )
        ],
        ids=["euclidean-only"],
    )
    def test__QeUltrasoftReferenceComparison__execute__gram_failure(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """Correct actions can give Gram 4I rather than I, a squared defect of 18."""
        result = comparison.execute(saved_bands=saved_bands, observations=observations)
        failures = [c for c in result.checks if c.outcome == "fail"]
        assert len(failures) == 4
        assert all("Gram" in c.subject and c.squared_value == 18 for c in failures)

    @pytest.mark.parametrize(
        "saved_bands",
        [
            ComplexMatrixQuantity(
                magnitude=np.eye(6, dtype=np.complex128)[:, [2, 2]], unit=Unitless()
            )
        ],
        ids=["duplicate-state"],
    )
    def test__QeUltrasoftReferenceComparison__execute__dependent_frame(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """No pseudoinverse or silently dropped direction."""
        with pytest.raises(ValueError, match="dependent saved frame"):
            comparison.execute(saved_bands=saved_bands, observations=observations)

    @pytest.mark.parametrize(
        "saved_bands",
        [
            ComplexMatrixQuantity(
                magnitude=np.array(
                    [[0.5, 0], [0, 0], [0, 0.5], [0, 0], [0, 0], [0.5j, 0]],
                    dtype=np.complex128,
                ),
                unit=Unitless(),
            )
        ],
        ids=["first-probe-in-span"],
    )
    def test__QeUltrasoftReferenceComparison__execute__coverage_not_gram(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """The first complex probe lies in a perfectly S-orthonormal span."""
        result = comparison.execute(saved_bands=saved_bands, observations=observations)
        assert [
            (c.subject, c.column) for c in result.checks if c.outcome != "pass"
        ] == [("outside saved span", 1), ("outside signal", 1)]

    def test__QeUltrasoftReferenceComparison__execute__paired_channel_reversal(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """Reversing projector columns and both Q axes leaves every response valid."""

        def reverse(site: QeUltrasoftSiteFactors) -> QeUltrasoftSiteFactors:
            p, q = site.projectors, site.augmentation
            return replace(
                site,
                projector_channels=(2, 1),
                augmentation_channels=(2, 1),
                projectors=replace(p, magnitude=p.magnitude[:, ::-1]),
                augmentation=replace(q, magnitude=q.magnitude[::-1, ::-1]),
            )

        supplied = comparison.candidate_overlap
        relabeled = replace(
            comparison,
            candidate_overlap=replace(
                supplied, sites=tuple(map(reverse, supplied.sites))
            ),
            original_sites=tuple(map(reverse, comparison.original_sites)),
            instrumented_sites=tuple(map(reverse, comparison.instrumented_sites)),
        )
        result = relabeled.execute(saved_bands=saved_bands, observations=observations)
        assert result.outcome == "pass"

    def test__QeUltrasoftReferenceComparison__execute__strict_half_margin(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """One off-diagonal error 1/2 gives D=L/2 and skew defect squared 1/2."""
        sweep = observations[4]
        c = sweep.candidate.correction
        values = c.magnitude.copy()
        values[1, 0] += 0.5
        changed = replace(
            sweep,
            candidate=replace(sweep.candidate, correction=replace(c, magnitude=values)),
        )
        result = comparison.execute(
            saved_bands=saved_bands,
            observations=(*observations[:4], changed, observations[-1]),
        )
        checks = {c.subject: c for c in result.checks if c.block is None}
        margin = checks["positive margin"]
        assert margin.squared_value == margin.squared_limits[0] == 1
        assert margin.outcome == "fail"
        assert checks["candidate correction Hermiticity"].squared_value == Fraction(
            1, 2
        )

    def test__QeUltrasoftReferenceComparison__execute__rotation_fault(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """Using unrotated outputs on rotated probes violates the gauge control."""
        final = observations[-1]
        wrong = replace(
            final,
            candidate=replace(final.candidate, full=observations[0].candidate.full),
        )
        result = comparison.execute(
            saved_bands=saved_bands, observations=(*observations[:-1], wrong)
        )
        rotation = [c for c in result.checks if c.subject == "candidate full rotation"]
        assert all(c.outcome == "fail" for c in rotation)
        assert [c.squared_value for c in rotation] == [
            Fraction(8),
            Fraction(8),
            Fraction(16),
        ]
