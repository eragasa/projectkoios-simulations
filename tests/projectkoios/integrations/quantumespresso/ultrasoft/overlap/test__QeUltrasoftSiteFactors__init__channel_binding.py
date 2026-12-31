"""Software checks on QeUltrasoftSiteFactors, not UPF or projector generation."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftSiteFactors,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, PhysicalUnit, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftSiteFactors:
    """Exercise the site-local declarations independently of overlap evaluation."""

    @pytest.mark.parametrize(
        ("channels", "error", "message"),
        [
            pytest.param(
                (2, 1), ValueError, "orders differ", id="unpaired-permutation"
            ),
            pytest.param((1, 1), ValueError, "duplicate", id="collapsed-copy"),
            pytest.param((1,), ValueError, "incomplete", id="missing-copy"),
            pytest.param((True, 2), TypeError, "integer", id="boolean-index"),
        ],
    )
    def test__QeUltrasoftSiteFactors__init__channel_binding(
        self,
        *,
        site: QeUltrasoftSiteFactors,
        channels: tuple[int, ...],
        error: type[TypeError] | type[ValueError],
        message: str,
    ) -> None:
        """Do not silently match incompatible local axes by position.

        Parameters
        ----------
        site, channels, error, message
            Common site, inconsistent augmentation labels and expected failure.
        """
        identity = ComplexMatrixQuantity(
            magnitude=np.eye(2, dtype=np.complex128), unit=Unitless()
        )
        with pytest.raises(error, match=message):
            replace(
                site,
                projectors=identity,
                augmentation=identity,
                projector_channels=(1, 2),
                augmentation_channels=channels,
            )

    @pytest.mark.parametrize(
        "entry",
        [
            pytest.param(1j, id="imaginary-diagonal"),
            pytest.param(1e-30j, id="nonzero-is-not-zero"),
        ],
    )
    def test__QeUltrasoftSiteFactors__init__hermiticity(
        self, *, site: QeUltrasoftSiteFactors, entry: complex
    ) -> None:
        """Never symmetrize a non-Hermitian input block.

        Parameters
        ----------
        site, entry
            One expanded channel and a deliberately nonreal diagonal.
        """
        with pytest.raises(ValueError, match="Hermitian"):
            replace(
                site,
                augmentation=ComplexMatrixQuantity(
                    magnitude=np.array([[entry]], dtype=np.complex128), unit=Unitless()
                ),
            )

    def test__QeUltrasoftSiteFactors__init__channel_dimension(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Require the augmentation dimension to match projector multiplicity.

        Parameters
        ----------
        site
            One-channel site to receive an incompatible two-channel matrix.
        """
        with pytest.raises(ValueError, match="declared channels"):
            replace(
                site,
                augmentation=ComplexMatrixQuantity(
                    magnitude=np.eye(2, dtype=np.complex128), unit=Unitless()
                ),
            )

    def test__QeUltrasoftSiteFactors__init__augmentation_unit(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Reject energy factors in the normalized dimensionless convention.

        Parameters
        ----------
        site
            Otherwise valid site with the same numerical entries.
        """
        with pytest.raises(TypeError, match="unitless"):
            replace(
                site,
                augmentation=replace(site.augmentation, unit=PhysicalUnit("hartree")),
            )
