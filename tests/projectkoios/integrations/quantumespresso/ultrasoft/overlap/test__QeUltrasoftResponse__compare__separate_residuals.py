"""Verify QeUltrasoftResponse diagnostics, without native reference evidence."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftOverlap,
    QeUltrasoftResponse,
    QeUltrasoftSiteFactors,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, ScalarQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftResponse:
    """Keep scale-aware errors distinct from reference availability and acceptance."""

    def test__QeUltrasoftResponse__compare__analytical_reference(
        self, *, site: QeUltrasoftSiteFactors, reference: QeUltrasoftResponse
    ) -> None:
        """Compare both computed blocks against exact complex columns.

        Parameters
        ----------
        site, reference
            Known eigenvalues one and two give Frobenius norms sqrt(5) and one.
        """
        observed = QeUltrasoftOverlap(sites=(site,)).execute(
            basis=site.basis, probes=reference.probes
        )
        errors = observed.compare(reference=reference)
        zero = ScalarQuantity(magnitude=0.0, unit=Unitless())
        assert errors.full.absolute == errors.full.relative == zero
        assert errors.correction.absolute == errors.correction.relative == zero
        assert errors.correction.reference_norm == ScalarQuantity(
            magnitude=1.0, unit=Unitless()
        )
        assert errors.full.reference_norm.unit == Unitless()
        assert errors.full.reference_norm.magnitude == pytest.approx(
            math.sqrt(5), abs=5e-16, rel=0.0
        )

    def test__QeUltrasoftResponse__compare__identity_substitution(
        self, *, reference: QeUltrasoftResponse
    ) -> None:
        """A missing augmentation has relative correction error one, not 1/sqrt(5).

        Parameters
        ----------
        reference
            Exact independent rank-one control. The binary64 allowance covers
            rounding of the norm and division, not scientific uncertainty.
        """
        identity = replace(
            reference,
            full=reference.probes,
            correction=replace(
                reference.correction, magnitude=np.zeros((2, 2), dtype=np.complex128)
            ),
        )
        errors = identity.compare(reference=reference)
        assert (
            errors.full.absolute.magnitude
            == errors.correction.absolute.magnitude
            == 1.0
        )
        assert errors.full.relative is not None
        assert errors.full.relative.magnitude == pytest.approx(
            1 / math.sqrt(5), abs=2e-16, rel=0.0
        )
        assert errors.correction.relative == ScalarQuantity(
            magnitude=1.0, unit=Unitless()
        )
        reverse = reference.compare(reference=identity)
        assert reverse.correction.reference_norm.magnitude == 0.0
        assert reverse.correction.absolute.magnitude == 1.0
        assert reverse.correction.relative is None

    def test__QeUltrasoftResponse__compare__masked_correction(
        self, *, site: QeUltrasoftSiteFactors, reference: QeUltrasoftResponse
    ) -> None:
        """An augmentation lost in binary64 addition must survive comparison.

        Parameters
        ----------
        site, reference
            One site with beta=e1 and Q=2^-600. Squaring this signal directly
            underflows; adding it to one rounds back to one.
        """
        signal = 2.0**-600
        factor = replace(
            site,
            projectors=replace(
                site.projectors, magnitude=np.array([[1], [0]], dtype=np.complex128)
            ),
            augmentation=replace(
                site.augmentation, magnitude=np.array([[signal]], dtype=np.complex128)
            ),
        )
        result = QeUltrasoftOverlap(sites=(factor,)).execute(
            basis=site.basis, probes=reference.probes
        )
        missing = replace(
            reference,
            full=reference.probes,
            correction=ComplexMatrixQuantity(
                magnitude=np.zeros((2, 2), dtype=np.complex128), unit=Unitless()
            ),
        )
        errors = missing.compare(reference=result)
        assert errors.full.absolute.magnitude == 0.0
        assert errors.correction.absolute.magnitude == signal
        assert errors.correction.relative == ScalarQuantity(
            magnitude=1.0, unit=Unitless()
        )

    def test__QeUltrasoftResponse__compare__unrepresentable_ratio(
        self, *, reference: QeUltrasoftResponse
    ) -> None:
        """Reject an overflowing relative discrepancy for a nonzero reference.

        Parameters
        ----------
        reference
            The smallest positive binary64 entry is not an absent correction.
        """
        tiny = np.zeros((2, 2), dtype=np.complex128)
        tiny[0, 0] = math.ulp(0.0)
        small = replace(
            reference,
            full=reference.probes,
            correction=replace(reference.correction, magnitude=tiny),
        )
        with pytest.raises(FloatingPointError, match="relative discrepancy"):
            reference.compare(reference=small)

    def test__QeUltrasoftResponse__compare__uncorrelated_probes(
        self, *, reference: QeUltrasoftResponse
    ) -> None:
        """Never compare responses with a different probe-column order.

        Parameters
        ----------
        reference
            Fixed analytical outputs with swapped input labels as a negative control.
        """
        swapped = replace(
            reference,
            probes=replace(
                reference.probes, magnitude=reference.probes.magnitude[:, ::-1]
            ),
        )
        with pytest.raises(ValueError, match="reference probes"):
            swapped.compare(reference=reference)
