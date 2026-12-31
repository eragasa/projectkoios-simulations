"""Small exact software controls shared by the synthetic ultrasoft tests."""

from __future__ import annotations

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftBasis,
    QeUltrasoftResponse,
    QeUltrasoftSiteFactors,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless


@pytest.fixture
def basis() -> QeUltrasoftBasis:
    """Identify the same unsorted two-row support across independent controls.

    Returns
    -------
    QeUltrasoftBasis
        Synthetic source and nontrivial point number, without a native file.
    """
    return QeUltrasoftBasis(
        source_id="synthetic",
        point_index=2,
        miller_indices=np.array([[1, -1, 2], [0, 0, 0]], dtype=np.int64),
    )


@pytest.fixture
def site(basis: QeUltrasoftBasis) -> QeUltrasoftSiteFactors:
    """Use the complex rank-one example from the requirements.

    Parameters
    ----------
    basis
        Common order for the two projector entries.

    Returns
    -------
    QeUltrasoftSiteFactors
        One dimensionless column (1,i) with weight one half.
    """
    return QeUltrasoftSiteFactors(
        basis=basis,
        atom_index=1,
        projector_channels=(1,),
        augmentation_channels=(1,),
        projectors=ComplexMatrixQuantity(
            magnitude=np.array([[1], [1j]], dtype=np.complex128), unit=Unitless()
        ),
        augmentation=ComplexMatrixQuantity(
            magnitude=np.array([[0.5]], dtype=np.complex128), unit=Unitless()
        ),
    )


@pytest.fixture
def reference(basis: QeUltrasoftBasis) -> QeUltrasoftResponse:
    """Supply the analytical identity-probe columns without calling the action.

    Parameters
    ----------
    basis
        Source and Miller order shared with the rank-one example.

    Returns
    -------
    QeUltrasoftResponse
        Exact full and correction matrices; no native reference is implied.
    """
    return QeUltrasoftResponse(
        basis=basis,
        probes=ComplexMatrixQuantity(
            magnitude=np.eye(2, dtype=np.complex128), unit=Unitless()
        ),
        full=ComplexMatrixQuantity(
            magnitude=np.array([[1.5, -0.5j], [0.5j, 1.5]], dtype=np.complex128),
            unit=Unitless(),
        ),
        correction=ComplexMatrixQuantity(
            magnitude=np.array([[0.5, -0.5j], [0.5j, 0.5]], dtype=np.complex128),
            unit=Unitless(),
        ),
    )
