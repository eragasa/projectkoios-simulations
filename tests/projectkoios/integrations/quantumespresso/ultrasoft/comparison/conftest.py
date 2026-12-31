"""Synthetic two-site schedule with analytic responses in a different row order."""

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
from projectkoios.numerics.numpy.typing import Complex128Array
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless


def _matrix(values: Complex128Array, /) -> ComplexMatrixQuantity:
    return ComplexMatrixQuantity(magnitude=values, unit=Unitless())


@pytest.fixture
def rows() -> int:
    return 6


@pytest.fixture
def strength() -> float:
    return 1.0


@pytest.fixture
def saved_bands(rows: int) -> ComplexMatrixQuantity:
    """Rows three and four have overlap eigenvalue four, not one."""
    frame = np.zeros((rows, 2), dtype=np.complex128)
    frame[2, 0] = frame[3, 1] = 0.5
    return _matrix(frame)


@pytest.fixture
def comparison(rows: int, strength: float) -> QeUltrasoftReferenceComparison:
    """Cycle the reference rows; global indices have gaps and labels are unsorted."""
    labels = np.array([(k % 3, 1 - k, 2 * k - 3) for k in range(rows)], dtype=np.int64)
    basis = QeUltrasoftBasis(
        source_id="synthetic", point_index=3, miller_indices=labels
    )
    order = np.roll(np.arange(rows), 2)
    native = replace(basis, miller_indices=labels[order])
    projectors = np.zeros((rows, 2), dtype=np.complex128)
    projectors[0, 0] = projectors[1, 1] = 1
    projectors[-1, 0] = 1j
    projectors.imag[-2, 1] = -1
    first = QeUltrasoftSiteFactors(
        basis=basis,
        atom_index=1,
        projectors=_matrix(projectors),
        projector_channels=(1, 2),
        augmentation_channels=(1, 2),
        augmentation=_matrix(
            strength * np.array([[0.5, 0.25], [0.25, 0.5]], dtype=np.complex128)
        ),
    )
    other = np.zeros_like(projectors)
    other[2, 0] = 1 + 1j
    other[3, 1] = 1
    second = replace(
        first,
        atom_index=2,
        projectors=_matrix(other),
        augmentation=_matrix(np.array([[1.5, 0], [0, 3]], dtype=np.complex128)),
    )
    sites = (first, second)
    reference = tuple(
        replace(
            site, basis=native, projectors=_matrix(site.projectors.magnitude[order])
        )
        for site in sites
    )
    return QeUltrasoftReferenceComparison(
        candidate_overlap=QeUltrasoftOverlap(sites=sites),
        original_sites=reference,
        instrumented_sites=tuple(replace(s) for s in reference),
        global_indices=np.array(3 * order + 5, dtype=np.int64),
    )


@pytest.fixture
def observations(
    comparison: QeUltrasoftReferenceComparison,
    saved_bands: ComplexMatrixQuantity,
    rows: int,
    strength: float,
) -> tuple[QeUltrasoftProbeObservations, ...]:
    """Use literal correction entries, not a second call to the supplied action."""
    action = np.zeros((rows, rows), dtype=np.complex128)
    support = [0, 1, rows - 2, rows - 1]
    action[np.ix_(support, support)] = (
        strength
        / 4
        * np.array(
            [[2, 1, 1j, -2j], [1, 2, 2j, -1j], [-1j, -2j, 2, -1], [2j, 1j, -1, 2]]
        )
    )
    action[2, 2] = action[3, 3] = 3
    frame = saved_bands.magnitude
    pair = np.zeros((rows, 2), dtype=np.complex128)
    pair[0, 0] = pair[1, 1] = 1
    pair.imag[-1, 0] = 1
    pair.imag[-2, 1] = -1
    rotated = frame[:, [1, 0]].copy()
    # Real and imaginary parts, including the specified signs of zeros.
    rotated.real = frame.imag[:, [1, 0]] * [-1, 1]
    rotated.imag = frame.real[:, [1, 0]] * [1, -1]
    identity = np.eye(rows, dtype=np.complex128)
    first = identity[:, :1]
    sweep = np.split(identity, list(range(16, rows, 16)), axis=1)
    blocks = []
    order = np.roll(np.arange(rows), 2)
    for probe in (frame, first, pair, first, *sweep, rotated):
        correction = action @ probe
        expected = QeUltrasoftResponse(
            basis=comparison.original_sites[0].basis,
            probes=_matrix(probe[order]),
            correction=_matrix(correction[order]),
            full=_matrix((probe + correction)[order]),
        )
        candidate = comparison.candidate_overlap.execute(
            basis=comparison.candidate_overlap.sites[0].basis, probes=_matrix(probe)
        )
        blocks.append(
            QeUltrasoftProbeObservations(
                original_probes=_matrix(probe[order]),
                original_full=_matrix((probe + correction)[order]),
                instrumented=expected,
                candidate=candidate,
            )
        )
    return tuple(blocks)
