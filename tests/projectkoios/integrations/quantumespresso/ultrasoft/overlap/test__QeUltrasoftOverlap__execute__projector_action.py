"""Verify QeUltrasoftOverlap actions on exact, synthetic dimensionless data.

These are software controls for the specified algebra, not a QE comparison.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftOverlap,
    QeUltrasoftResponse,
    QeUltrasoftSiteFactors,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, PhysicalUnit, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftOverlap:
    """Check conjugation, channel order and covariance without generating factors."""

    def test__QeUltrasoftOverlap__execute__complex_columns(
        self, *, site: QeUltrasoftSiteFactors, reference: QeUltrasoftResponse
    ) -> None:
        """Resolve the two off-diagonal signs on a simultaneous identity probe.

        Parameters
        ----------
        site, reference
            Complex projector and independent analytical columns.
        """
        overlap = QeUltrasoftOverlap(sites=(site,))
        result = overlap.execute(basis=reference.basis, probes=reference.probes)
        assert result.full.unit == result.correction.unit == Unitless()
        np.testing.assert_array_equal(
            result.full.magnitude, reference.full.magnitude, strict=True
        )
        np.testing.assert_array_equal(
            result.correction.magnitude, reference.correction.magnitude, strict=True
        )
        with pytest.raises(ValueError, match="WRITEABLE"):
            result.full.magnitude.setflags(write=True)

    def test__QeUltrasoftOverlap__execute__fresh_projection(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """The second probe can see augmentation completely absent on the first.

        Parameters
        ----------
        site
            Eigenvectors (1,-i) and (1,i) have eigenvalues one and two.
        """
        overlap = QeUltrasoftOverlap(sites=(site,))
        dark = ComplexMatrixQuantity(
            magnitude=np.array([[1], [-1j]], dtype=np.complex128), unit=Unitless()
        )
        bright = ComplexMatrixQuantity(
            magnitude=np.array([[1], [1j]], dtype=np.complex128), unit=Unitless()
        )
        first = overlap.execute(basis=site.basis, probes=dark)
        second = overlap.execute(basis=site.basis, probes=bright)
        np.testing.assert_array_equal(first.full.magnitude, dark.magnitude)
        np.testing.assert_array_equal(second.full.magnitude, [[2], [2j]])

    def test__QeUltrasoftOverlap__execute__band_rotation(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Exchanging probe columns and multiplying the second by i acts on SX too.

        Parameters
        ----------
        site
            Complex projector applied to (e2, i e1).
        """
        rotated = ComplexMatrixQuantity(
            magnitude=np.array([[0, 1j], [1, 0]], dtype=np.complex128), unit=Unitless()
        )
        response = QeUltrasoftOverlap(sites=(site,)).execute(
            basis=site.basis, probes=rotated
        )
        np.testing.assert_array_equal(
            response.full.magnitude, [[-0.5j, 1.5j], [1.5, -0.5]]
        )

    def test__QeUltrasoftOverlap__execute__miller_relabeling(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """A consistent row swap takes the first output column to (i/2,3/2).

        Parameters
        ----------
        site
            Relabel both the support and the projector, not the channel index.
        """
        swapped = replace(site.basis, miller_indices=site.basis.miller_indices[::-1])
        factor = replace(
            site,
            basis=swapped,
            projectors=replace(
                site.projectors, magnitude=site.projectors.magnitude[::-1]
            ),
        )
        probe = ComplexMatrixQuantity(
            magnitude=np.array([[0], [1]], dtype=np.complex128), unit=Unitless()
        )
        response = QeUltrasoftOverlap(sites=(factor,)).execute(
            basis=swapped, probes=probe
        )
        np.testing.assert_array_equal(response.full.magnitude, [[0.5j], [1.5]])

    @pytest.mark.parametrize(
        "order",
        [
            pytest.param((1, 2), id="source-channels"),
            pytest.param((2, 1), id="paired-exchange"),
        ],
    )
    def test__QeUltrasoftOverlap__execute__multiple_atoms(
        self,
        *,
        site: QeUltrasoftSiteFactors,
        reference: QeUltrasoftResponse,
        order: tuple[int, int],
    ) -> None:
        """Add a second atom with two distinct copies and complex mixing.

        Parameters
        ----------
        site, reference, order
            Rank-one first atom, identity probes and the second atom's
            common projector/augmentation order. Its original Q adds 2 and
            3 on the diagonal and +i/4 above the diagonal.
        """
        permutation = np.array(order) - 1
        q = np.array([[2, 0.25j], [-0.25j, 3]], dtype=np.complex128)
        second = replace(
            site,
            atom_index=2,
            projector_channels=order,
            augmentation_channels=order,
            projectors=replace(
                site.projectors,
                magnitude=np.eye(2, dtype=np.complex128)[:, permutation],
            ),
            augmentation=replace(
                site.augmentation, magnitude=q[np.ix_(permutation, permutation)]
            ),
        )
        result = QeUltrasoftOverlap(sites=(site, second)).execute(
            basis=reference.basis, probes=reference.probes
        )
        np.testing.assert_array_equal(
            result.full.magnitude, [[3.5, -0.25j], [0.25j, 4.5]]
        )

    @pytest.mark.parametrize(
        "change",
        [
            pytest.param("point", id="different-point"),
            pytest.param("source", id="different-source"),
            pytest.param("rows", id="unpaired-swap"),
        ],
    )
    def test__QeUltrasoftOverlap__execute__mismatched_basis(
        self, *, site: QeUltrasoftSiteFactors, change: str
    ) -> None:
        """Reject uncorrelated probes even when the dimensions match.

        Parameters
        ----------
        site, change
            Original factors and exactly one label disagreement.
        """
        basis = site.basis
        if change == "point":
            other = replace(basis, point_index=1)
        elif change == "source":
            other = replace(basis, source_id="other")
        else:
            other = replace(basis, miller_indices=basis.miller_indices[::-1])
        with pytest.raises(ValueError, match="ordered Miller basis"):
            QeUltrasoftOverlap(sites=(site,)).execute(
                basis=other, probes=site.projectors
            )

    @pytest.mark.parametrize(
        "shape",
        [
            pytest.param((1, 1), id="wrong-support"),
            pytest.param((2, 0), id="zero-columns"),
            pytest.param((2, 1025), id="column-limit"),
        ],
    )
    def test__QeUltrasoftOverlap__execute__probe_dimensions(
        self, *, site: QeUltrasoftSiteFactors, shape: tuple[int, int]
    ) -> None:
        """Reject invalid probe blocks before forming any products.

        Parameters
        ----------
        site, shape
            Two-row basis and an incompatible or out-of-profile shape.
        """
        probes = ComplexMatrixQuantity(
            magnitude=np.zeros(shape, dtype=np.complex128), unit=Unitless()
        )
        with pytest.raises(ValueError, match="probes"):
            QeUltrasoftOverlap(sites=(site,)).execute(basis=site.basis, probes=probes)

    def test__QeUltrasoftOverlap__execute__probe_unit(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Do not reinterpret a dimensional array as normalized coefficients.

        Parameters
        ----------
        site
            Valid support and shape with a deliberately wrong probe unit.
        """
        with pytest.raises(TypeError, match="unitless"):
            QeUltrasoftOverlap(sites=(site,)).execute(
                basis=site.basis,
                probes=replace(site.projectors, unit=PhysicalUnit("bohr")),
            )

    def test__QeUltrasoftOverlap__execute__overflow(
        self, *, site: QeUltrasoftSiteFactors
    ) -> None:
        """Reject an unrepresentable doubled eigenvector, not a partial response.

        Parameters
        ----------
        site
            The probe is the largest finite multiple of the bright direction.
        """
        probes = replace(
            site.projectors,
            magnitude=site.projectors.magnitude * np.finfo(np.float64).max,
        )
        with pytest.raises(FloatingPointError):
            QeUltrasoftOverlap(sites=(site,)).execute(basis=site.basis, probes=probes)
