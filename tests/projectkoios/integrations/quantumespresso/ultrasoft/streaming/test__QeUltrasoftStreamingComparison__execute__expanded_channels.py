"""Two 18-channel sites, a 20-column frame and an independently known cancellation."""

from __future__ import annotations

import gc
import weakref
from collections.abc import Iterator
from dataclasses import replace
from fractions import Fraction

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftProbeObservations,
    QeUltrasoftReferenceComparison,
)
from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftBasis,
    QeUltrasoftOverlap,
    QeUltrasoftResponse,
    QeUltrasoftSiteFactors,
)
from projectkoios.integrations.quantumespresso.ultrasoft.streaming import (
    QeUltrasoftStreamingComparison,
)
from projectkoios.numerics.numpy.typing import Complex128Array
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftStreamingComparison:
    def _matrix(self, values: Complex128Array, /) -> ComplexMatrixQuantity:
        return ComplexMatrixQuantity(magnitude=values, unit=Unitless())

    def _sites(self, *, rows: int) -> tuple[QeUltrasoftSiteFactors, ...]:
        basis = QeUltrasoftBasis(
            source_id="synthetic-expanded",
            point_index=1,
            miller_indices=np.arange(3 * rows, dtype=np.int64).reshape(rows, 3),
        )
        channels = tuple(range(1, 19))
        sites = []
        for i in range(2):
            beta = np.zeros((rows, 18), dtype=np.complex128)
            beta[2 + 10 * i : 12 + 10 * i, :10] = np.eye(10)
            beta[i, 10] = 1
            beta[-1 - i, 10] = 1j * (1 - 2 * i)
            beta[22 + i, 11:13] = 0.5
            beta[24:29, 13:] = np.eye(5) * (1 + 1j * i)
            q = np.eye(18, dtype=np.complex128)
            q[:10, :10] *= 3
            q[11, 12] = q[12, 11] = -1
            q[12, 12] = 1 + 2.0**-24
            sites.append(
                QeUltrasoftSiteFactors(
                    basis=basis,
                    atom_index=i + 1,
                    projectors=self._matrix(beta),
                    augmentation=self._matrix(q),
                    projector_channels=channels,
                    augmentation_channels=channels,
                )
            )
        return tuple(sites)

    def _observations(
        self, *, overlap: QeUltrasoftOverlap, frame: Complex128Array, inject: bool
    ) -> Iterator[QeUltrasoftProbeObservations]:
        rows = len(frame)
        basis = overlap.sites[0].basis
        first = np.zeros((rows, 1), dtype=np.complex128)
        first[0, 0] = 1
        pair = np.zeros((rows, 2), dtype=np.complex128)
        pair[0, 0] = pair[1, 1] = 1
        pair.imag[-1, 0], pair.imag[-2, 1] = 1, -1
        rotated = frame.copy()
        rotated.real[:, :2] = frame.imag[:, [1, 0]] * [-1, 1]
        rotated.imag[:, :2] = frame.real[:, [1, 0]] * [1, -1]

        def probes() -> Iterator[Complex128Array]:
            yield from (frame, first, pair, first)
            for start in range(0, rows, 16):
                width = min(rows - start, 16)
                tile = np.zeros((rows, width), dtype=np.complex128)
                for j in range(width):
                    tile[start + j, j] = 1
                yield tile
            yield rotated

        for block, x in enumerate(probes(), 1):
            # The two identical half-channels subtract exactly except for
            # 2^-24 / 4. The last five rows receive weights 1 + |1+i|^2.
            y = np.zeros_like(x)
            y[0] = x[0] - 1j * x[-1]
            y[-1] = 1j * y[0]
            y[1] = x[1] + 1j * x[-2]
            y[-2] = -1j * y[1]
            y[2:22] = 3 * x[2:22]
            y[22:24] = 2.0**-26 * x[22:24]
            y[24:29] = 3 * x[24:29]
            expected = QeUltrasoftResponse(
                basis=basis,
                probes=self._matrix(x),
                full=self._matrix(x + y),
                correction=self._matrix(y),
            )
            candidate = overlap.execute(basis=basis, probes=self._matrix(x))
            if inject and block == 6:
                bad = y.copy()
                bad[22, 6] += 2.0**-42
                candidate = replace(candidate, correction=self._matrix(bad))
            yield QeUltrasoftProbeObservations(
                original_probes=self._matrix(x),
                original_full=self._matrix(x + y),
                instrumented=expected,
                candidate=candidate,
            )

    def test__QeUltrasoftStreamingComparison__execute__release_interior_tile(
        self,
    ) -> None:
        """Check the reader can release earlier arrays before consuming the tail.

        Use fresh, lazily produced responses. An interior tile has no edge
        columns needed by the pair. Keeping the complete input would retain
        its arrays at the later yield; this does not assert a peak RSS bound.
        """
        rows = 81
        sites = self._sites(rows=rows)
        overlap = QeUltrasoftOverlap(sites=sites)
        stream = QeUltrasoftStreamingComparison(
            candidate_overlap=overlap,
            original_sites=sites,
            instrumented_sites=sites,
            global_indices=np.arange(1, rows + 1, dtype=np.int64),
        )
        frame = np.zeros((rows, 20), dtype=np.complex128)
        frame[2:22] = np.eye(20) / 2

        def tracked() -> Iterator[QeUltrasoftProbeObservations]:
            """Hold weak references only, and check before the ninth yield."""
            refs: list[weakref.ReferenceType[Complex128Array]] = []
            for i, block in enumerate(
                self._observations(overlap=overlap, frame=frame, inject=False), 1
            ):
                if i == 6:
                    refs = [
                        weakref.ref(matrix.magnitude)
                        for matrix in (
                            block.candidate.full,
                            block.instrumented.correction,
                            block.original_probes,
                        )
                    ]
                    assert all(ref() is not None for ref in refs)
                if i == 9:
                    gc.collect()
                    assert len(refs) == 3 and all(ref() is None for ref in refs)
                yield block

        assert (
            stream.execute(
                saved_bands=self._matrix(frame), observations=tracked()
            ).outcome
            == "pass"
        )

    @pytest.mark.parametrize(
        "rows", [32, 37], ids=["dense-crosscheck", "partial-third-tile"]
    )
    @pytest.mark.parametrize(
        "inject", [False, True], ids=["exact", "relative-only-fault"]
    )
    def test__QeUltrasoftStreamingComparison__execute__cancelling_channels(
        self, *, rows: int, inject: bool
    ) -> None:
        sites = self._sites(rows=rows)
        overlap = QeUltrasoftOverlap(sites=sites)
        indices = np.arange(1, rows + 1, dtype=np.int64)
        stream = QeUltrasoftStreamingComparison(
            candidate_overlap=overlap,
            original_sites=sites,
            instrumented_sites=sites,
            global_indices=indices,
        )
        frame = np.zeros((rows, 20), dtype=np.complex128)
        frame[2:22] = np.eye(20) / 2
        result = stream.execute(
            saved_bands=self._matrix(frame),
            observations=self._observations(
                overlap=overlap, frame=frame, inject=inject
            ),
        )
        assert result.outcome == ("fail" if inject else "pass")
        if rows == 32:
            dense = QeUltrasoftReferenceComparison(
                candidate_overlap=overlap,
                original_sites=sites,
                instrumented_sites=sites,
                global_indices=indices,
            )
            expected = dense.execute(
                saved_bands=self._matrix(frame),
                observations=tuple(
                    self._observations(overlap=overlap, frame=frame, inject=inject)
                ),
            )
            assert result.outcome == expected.outcome
            if inject:
                assert [c for c in result.checks if c.block == 6] == [
                    c for c in expected.checks if c.block == 6
                ]
        if inject:
            checks = {
                c.subject: c for c in result.checks if c.block == 6 and c.column == 7
            }
            scale = checks["candidate correction scale"]
            assert scale.squared_value == Fraction(1, 2**84)
            assert scale.squared_limits == ((1 + Fraction(1, 2**26)) ** 2 / 2**78,) * 2
            assert scale.outcome == "pass"
            assert checks["candidate correction relative"].outcome == "fail"
