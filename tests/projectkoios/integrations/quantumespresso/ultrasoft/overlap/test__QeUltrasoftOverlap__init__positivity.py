"""Software verification of QeUltrasoftOverlap bounds, not a native metric proof."""

from __future__ import annotations

import math
from dataclasses import replace
from fractions import Fraction

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftOverlap,
    QeUltrasoftSiteFactors,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, ScalarQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftOverlap:
    """Distinguish a positive lower bound from an eigenvalue or a physical claim."""

    def test__QeUltrasoftOverlap__init__round_down(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Round down when the binary64 nearest value overstates the minimum.

        Parameters
        ----------
        site
            The rank-one column has squared norm two, hence for negative q
            the exact minimum is 1 + 2q.
        """
        factor = replace(
            site,
            augmentation=ComplexMatrixQuantity(
                magnitude=np.array([[-(2.0**-56)]], dtype=np.complex128),
                unit=Unitless(),
            ),
        )
        lower = QeUltrasoftOverlap(sites=(factor,)).positive_lower_bound
        assert lower == ScalarQuantity(
            magnitude=math.nextafter(1.0, 0.0), unit=Unitless()
        )
        assert Fraction(lower.magnitude) < 1 - Fraction(1, 2**55) < 1

    @pytest.mark.parametrize(
        "weight",
        [
            pytest.param(-0.5, id="zero-eigenvalue"),
            pytest.param(-1.0, id="negative-eigenvalue"),
        ],
    )
    def test__QeUltrasoftOverlap__init__nonpositive_direction(
        self, *, site: QeUltrasoftSiteFactors, weight: float
    ) -> None:
        """Reject a bad direction even when probes could miss it entirely.

        Parameters
        ----------
        site, weight
            Rank-one column and weight with 1 + 2q nonpositive.
        """
        factor = replace(
            site,
            augmentation=ComplexMatrixQuantity(
                magnitude=np.array([[weight]], dtype=np.complex128), unit=Unitless()
            ),
        )
        with pytest.raises(ValueError, match="positive overlap not established"):
            QeUltrasoftOverlap(sites=(factor,))

    def test__QeUltrasoftOverlap__init__inconclusive_bound(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Fail closed for a positive example outside the sufficient criterion.

        Parameters
        ----------
        site
            Replaced by identity projectors and Q with eigenvalues +/- 3/4.
            The overlap minimum is 1/4 but the bound subtracts 3/4 twice.
        """
        factor = replace(
            site,
            projector_channels=(1, 2),
            augmentation_channels=(1, 2),
            projectors=ComplexMatrixQuantity(
                magnitude=np.eye(2, dtype=np.complex128), unit=Unitless()
            ),
            augmentation=ComplexMatrixQuantity(
                magnitude=np.array([[0, -0.75j], [0.75j, 0]], dtype=np.complex128),
                unit=Unitless(),
            ),
        )
        with pytest.raises(ValueError, match="sufficient bound"):
            QeUltrasoftOverlap(sites=(factor,))

    def test__QeUltrasoftOverlap__init__unequal_channel_losses(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Only a negative row margin costs a projector norm in the bound.

        Parameters
        ----------
        site
            Two synthetic channels. The off-diagonal real and imaginary
            magnitudes total 3/16. The first diagonal covers it; the second
            falls short by 1/16 and its column has squared norm five.
        """
        factor = replace(
            site,
            projector_channels=(1, 2),
            augmentation_channels=(1, 2),
            projectors=replace(
                site.projectors,
                magnitude=np.array([[3, 1], [0, 2j]], dtype=np.complex128),
            ),
            augmentation=replace(
                site.augmentation,
                magnitude=np.array(
                    [[0.25, 0.125 + 0.0625j], [0.125 - 0.0625j, 0.125]],
                    dtype=np.complex128,
                ),
            ),
        )
        bound = QeUltrasoftOverlap(sites=(factor,)).positive_lower_bound
        assert bound == ScalarQuantity(magnitude=11 / 16, unit=Unitless())

    def test__QeUltrasoftOverlap__init__mixed_sources(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Do not assemble factors from different source labels.

        Parameters
        ----------
        site
            First atom, reused at a second position with a changed source.
        """
        second = replace(
            site, atom_index=2, basis=replace(site.basis, source_id="other")
        )
        with pytest.raises(ValueError, match="source, point"):
            QeUltrasoftOverlap(sites=(site, second))

    def test__QeUltrasoftOverlap__init__cumulative_loss(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Two site losses reaching unity cannot pass as independent successes.

        Parameters
        ----------
        site
            Two coincident synthetic columns, each subtracting one half.
        """
        factor = replace(
            site,
            augmentation=ComplexMatrixQuantity(
                magnitude=np.array([[-0.25]], dtype=np.complex128), unit=Unitless()
            ),
        )
        with pytest.raises(ValueError, match="sufficient bound"):
            QeUltrasoftOverlap(sites=(factor, replace(factor, atom_index=2)))

    def test__QeUltrasoftOverlap__init__missing_factors(self) -> None:
        """Missing factors must not yield an identity fallback."""
        with pytest.raises(ValueError, match="missing ultrasoft"):
            QeUltrasoftOverlap(sites=())

    def test__QeUltrasoftOverlap__init__duplicate_site(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Reject repeated site offsets rather than double-counting a site.

        Parameters
        ----------
        site
            One declared atom entered twice.
        """
        with pytest.raises(ValueError, match="atom order"):
            QeUltrasoftOverlap(sites=(site, site))
