"""Synthetic phases, disjoint supports and literal row actions in reversed order."""

from __future__ import annotations

from dataclasses import replace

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


def _matrix(values: Complex128Array, /) -> ComplexMatrixQuantity:
    return ComplexMatrixQuantity(magnitude=values, unit=Unitless())


@pytest.fixture
def rows() -> int:
    return 8


@pytest.fixture
def weight() -> float:
    return 1.5


@pytest.fixture
def frame(rows: int) -> ComplexMatrixQuantity:
    # The first column overlaps the first paired probe but does not contain it.
    values = np.zeros((rows, 2), dtype=np.complex128)
    values[0, 0] = values[2, 0] = 0.25
    values[-1, 0] = 0.25j
    values[4, 0] = values[3, 1] = 0.5
    return _matrix(values)


@pytest.fixture
def streaming(rows: int, weight: float) -> QeUltrasoftStreamingComparison:
    labels = np.array([(i, 1 - i, i % 3) for i in range(rows)], dtype=np.int64)
    basis = QeUltrasoftBasis(
        source_id="synthetic-stream", point_index=2, miller_indices=labels
    )
    native = replace(basis, miller_indices=labels[::-1])
    beta = np.zeros((rows, 2), dtype=np.complex128)
    beta[0, 0] = beta[1, 1] = 1
    beta[-1, 0], beta[-2, 1] = 1j, -1j
    weights = np.zeros((2, 2), dtype=np.complex128)
    weights[0, 0] = weights[1, 1] = weight
    first = QeUltrasoftSiteFactors(
        basis=basis,
        atom_index=1,
        projector_channels=(1, 2),
        augmentation_channels=(1, 2),
        projectors=_matrix(beta),
        augmentation=_matrix(weights),
    )
    local = np.zeros_like(beta)
    local[2, 0], local[3, 1] = 1 + 1j, 1
    second = replace(
        first,
        atom_index=2,
        projectors=_matrix(local),
        augmentation=_matrix(np.array([[1.5, 0], [0, 3]], dtype=np.complex128)),
    )
    reference = tuple(
        replace(site, basis=native, projectors=_matrix(site.projectors.magnitude[::-1]))
        for site in (first, second)
    )
    return QeUltrasoftStreamingComparison(
        candidate_overlap=QeUltrasoftOverlap(sites=(first, second)),
        original_sites=reference,
        instrumented_sites=tuple(replace(s) for s in reference),
        global_indices=np.arange(rows, 0, -1, dtype=np.int64) * 7,
    )


@pytest.fixture
def dense(streaming: QeUltrasoftStreamingComparison) -> QeUltrasoftReferenceComparison:
    return QeUltrasoftReferenceComparison(
        candidate_overlap=streaming.candidate_overlap,
        original_sites=streaming.original_sites,
        instrumented_sites=streaming.instrumented_sites,
        global_indices=streaming.global_indices,
    )


@pytest.fixture
def observations(
    streaming: QeUltrasoftStreamingComparison,
    frame: ComplexMatrixQuantity,
    weight: float,
    rows: int,
) -> tuple[QeUltrasoftProbeObservations, ...]:
    identity = np.eye(rows, dtype=np.complex128)
    first = identity[:, :1]
    pair = identity[:, :2].copy()
    pair.imag[-1, 0], pair.imag[-2, 1] = 1, -1
    rotated = frame.magnitude[:, [1, 0]].copy()
    rotated.real = frame.magnitude.imag[:, [1, 0]] * [-1, 1]
    rotated.imag = frame.magnitude.real[:, [1, 0]] * [1, -1]
    probes = (
        frame.magnitude,
        first,
        pair,
        first,
        *np.split(identity, range(16, rows, 16), axis=1),
        rotated,
    )
    results = []
    for x in probes:
        correction = np.zeros_like(x)
        correction[0] = weight * (x[0] - 1j * x[-1])
        correction[-1] = 1j * correction[0]
        correction[1] = weight * (x[1] + 1j * x[-2])
        correction[-2] = -1j * correction[1]
        correction[2:4] = 3 * x[2:4]
        ref = QeUltrasoftResponse(
            basis=streaming.original_sites[0].basis,
            probes=_matrix(x[::-1]),
            correction=_matrix(correction[::-1]),
            full=_matrix((x + correction)[::-1]),
        )
        candidate = streaming.candidate_overlap.execute(
            basis=streaming.candidate_overlap.sites[0].basis, probes=_matrix(x)
        )
        results.append(
            QeUltrasoftProbeObservations(
                original_probes=_matrix(x[::-1]),
                original_full=_matrix((x + correction)[::-1]),
                instrumented=ref,
                candidate=candidate,
            )
        )
    return tuple(results)
