"""Verify synthetic QeUltrasoftResponse Gram defects, not physical normalization."""

from __future__ import annotations

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftOverlap,
    QeUltrasoftSiteFactors,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, ScalarQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftResponse:
    """Test the metric Gram diagnostic against two exactly representable frames."""

    @pytest.mark.parametrize(
        ("scale", "defect"),
        [
            pytest.param(0.5, 0.0, id="metric-unit-vector"),
            pytest.param(1.0, 3.0, id="unnormalized-bright-direction"),
        ],
    )
    def test__QeUltrasoftResponse__orthonormality_defect__complex_column(
        self, *, site: QeUltrasoftSiteFactors, scale: float, defect: float
    ) -> None:
        """The bright vector has squared metric length four before scaling.

        Parameters
        ----------
        site, scale, defect
            Rank-one site, dyadic probe multiplier and exact unitless error.
        """
        probes = ComplexMatrixQuantity(
            magnitude=np.array([[scale], [1j * scale]], dtype=np.complex128),
            unit=Unitless(),
        )
        result = QeUltrasoftOverlap(sites=(site,)).execute(
            basis=site.basis, probes=probes
        )
        assert result.orthonormality_defect() == ScalarQuantity(
            magnitude=defect, unit=Unitless()
        )
