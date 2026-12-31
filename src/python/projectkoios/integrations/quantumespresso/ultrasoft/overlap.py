"""Apply and compare supplied scalar ultrasoft overlap factors.

The dimensionless factor convention here is for algebraic verification. No
UPF reader, QE factor export, native normalization or acceptance policy is
implied. In particular, a basis declaration is not source authentication.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction

import numpy as np

from projectkoios.numerics.linalg.frobenius import complex_matrix_frobenius
from projectkoios.numerics.numpy.typing import Complex128Array, Int64Array
from projectkoios.numerics.numpy.validation import (
    immutable_int64_array,
    validate_immutable_complex128_array,
)
from projectkoios.numerics.validation import exact_positive_integer
from projectkoios.physkit.units import ComplexMatrixQuantity, ScalarQuantity, Unitless


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class QeUltrasoftBasis:
    """Identify one declared source, one-based point and ordered Miller basis.

    Parameters
    ----------
    source_id
        Nonempty caller label, not a claim of authenticated QE provenance.
    point_index
        Positive built-in integer, excluding booleans.
    miller_indices
        Nonempty int64 array of unique integer triples, copied in row order.
    """

    source_id: str
    point_index: int
    miller_indices: Int64Array

    def __post_init__(self) -> None:
        """Detach the labels before checking the ordered support."""
        if type(self.source_id) is not str or not self.source_id.strip():
            raise ValueError("expected a nonempty source identifier")
        exact_positive_integer(self.point_index, "point_index")
        indices = immutable_int64_array(self.miller_indices, "Miller indices")
        if indices.ndim != 2 or indices.shape[1] != 3 or not indices.shape[0]:
            raise ValueError("expected a nonempty matrix of Miller triples")
        if indices.shape[0] > 65_536:
            raise ValueError("Miller basis exceeds the row limit")
        if np.unique(indices, axis=0).shape[0] != indices.shape[0]:
            raise ValueError("duplicate Miller index")
        object.__setattr__(self, "miller_indices", indices)

    def require_same(self, *, other: QeUltrasoftBasis) -> None:
        """Reject even a permutation unless all inputs were already relabeled."""
        if type(other) is not QeUltrasoftBasis:
            raise TypeError("expected a QeUltrasoftBasis")
        if (
            self.source_id != other.source_id
            or self.point_index != other.point_index
            or not np.array_equal(self.miller_indices, other.miller_indices)
        ):
            raise ValueError("source, point or ordered Miller basis differs")

    def _check_block(self, *, block: ComplexMatrixQuantity, name: str) -> None:
        """Require at least one dimensionless column on this support."""
        if type(block) is not ComplexMatrixQuantity or type(block.unit) is not Unitless:
            raise TypeError(f"{name} must be a unitless ComplexMatrixQuantity")
        values = validate_immutable_complex128_array(block.magnitude, name)
        if (
            values.ndim != 2
            or values.shape[0] != self.miller_indices.shape[0]
            or not values.shape[1]
        ):
            raise ValueError(f"{name} must have basis rows and nonempty columns")
        # Bound both tall blocks and the square channel and probe Gram matrices.
        if values.shape[1] > 1024 or values.size > 1_048_576:
            raise ValueError(f"{name} exceeds the overlap profile limits")


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class QeUltrasoftSiteFactors:
    """Bind one site's expanded projectors and Hermitian augmentation block.

    Parameters
    ----------
    basis, atom_index
        Declared plane-wave order and one-based atom number.
    projectors, augmentation
        Unitless complex128 matrices beta (n by r) and Q (r by r), in a
        supplied normalization where beta Q beta-adjoint is dimensionless.
    projector_channels, augmentation_channels
        Independent declarations of the ordered local channel numbers 1..r.
        Each radial and angular copy has its own number, not just an angular
        momentum label.
    """

    basis: QeUltrasoftBasis
    atom_index: int
    projectors: ComplexMatrixQuantity
    augmentation: ComplexMatrixQuantity
    projector_channels: tuple[int, ...]
    augmentation_channels: tuple[int, ...]

    def __post_init__(self) -> None:
        """Reject ambiguous labels or unequal axes rather than repairing Q."""
        if type(self.basis) is not QeUltrasoftBasis:
            raise TypeError("expected a QeUltrasoftBasis")
        exact_positive_integer(self.atom_index, "atom_index")
        self.basis._check_block(block=self.projectors, name="projectors")
        count = self.projectors.magnitude.shape[1]
        for labels in (self.projector_channels, self.augmentation_channels):
            if type(labels) is not tuple or any(type(i) is not int for i in labels):
                raise TypeError("expected a tuple of integer channel numbers")
            if sorted(labels) != list(range(1, count + 1)):
                raise ValueError("incomplete or duplicate local channels")
        if self.projector_channels != self.augmentation_channels:
            raise ValueError("projector and augmentation channel orders differ")
        if (
            type(self.augmentation) is not ComplexMatrixQuantity
            or type(self.augmentation.unit) is not Unitless
        ):
            raise TypeError("augmentation must be a unitless ComplexMatrixQuantity")
        q = validate_immutable_complex128_array(
            self.augmentation.magnitude, "augmentation"
        )
        if q.shape != (count, count) or not np.array_equal(q, q.conj().T):
            raise ValueError(
                "expected a Hermitian augmentation on the declared channels"
            )

    def _negative_bound(self) -> Fraction:
        """Bound the negative contribution exactly for the supplied binary entries.

        Each off-diagonal pair costs at most (|Re q|+|Im q|) times
        the sum of the two squared channel amplitudes. Only negative
        row margins require a projector-column norm bound.
        """
        loss = Fraction(0)
        for i, row in enumerate(self.augmentation.magnitude):
            deficit = -Fraction(float(row[i].real))
            for j, entry in enumerate(row):
                if i != j:
                    deficit += Fraction(abs(float(entry.real))) + Fraction(
                        abs(float(entry.imag))
                    )
            if deficit > 0:
                for entry in self.projectors.magnitude[:, i]:
                    loss += deficit * (
                        Fraction(float(entry.real)) ** 2
                        + Fraction(float(entry.imag)) ** 2
                    )
        return loss


@dataclass(frozen=True, slots=True, kw_only=True)
class _ResponseDiscrepancy:
    """Unitless Frobenius errors; relative error is absent for a zero reference."""

    absolute: ScalarQuantity
    reference_norm: ScalarQuantity
    relative: ScalarQuantity | None


@dataclass(frozen=True, slots=True, kw_only=True)
class _OverlapComparison:
    """Separate comparisons for SX and the independently supplied correction."""

    full: _ResponseDiscrepancy
    correction: _ResponseDiscrepancy


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class QeUltrasoftResponse:
    """Keep the correction before adding the identity contribution.

    Parameters
    ----------
    basis
        Common ordered basis for input and output.
    probes, full, correction
        Matching dimensionless complex128 columns X, SX and (S-I)X.
        Caller-supplied reference values are observations, not certifications.
    """

    basis: QeUltrasoftBasis
    probes: ComplexMatrixQuantity
    full: ComplexMatrixQuantity
    correction: ComplexMatrixQuantity

    def __post_init__(self) -> None:
        """Exclude implicit broadcasting and units inconsistent with the profile."""
        if type(self.basis) is not QeUltrasoftBasis:
            raise TypeError("expected a QeUltrasoftBasis")
        for block in (self.probes, self.full, self.correction):
            self.basis._check_block(block=block, name="response block")
            if block.magnitude.shape != self.probes.magnitude.shape:
                raise ValueError("response and probe column counts differ")

    def compare(self, *, reference: QeUltrasoftResponse) -> _OverlapComparison:
        """Compare exactly correlated probes without a pass threshold.

        Parameters
        ----------
        reference
            Separately supplied observations for precisely the same inputs.
            The caller is responsible for independent reference provenance.

        Returns
        -------
        _OverlapComparison
            Full and correction errors separately. A zero reference norm
            has no relative error. Nonrepresentable norms or ratios raise
            FloatingPointError rather than reporting agreement.
        """
        if type(reference) is not QeUltrasoftResponse:
            raise TypeError("expected a QeUltrasoftResponse")
        self.basis.require_same(other=reference.basis)
        if not np.array_equal(self.probes.magnitude, reference.probes.magnitude):
            raise ValueError("reference probes differ")
        with np.errstate(over="raise", invalid="raise"):
            return _OverlapComparison(
                full=self._discrepancy(actual=self.full, expected=reference.full),
                correction=self._discrepancy(
                    actual=self.correction, expected=reference.correction
                ),
            )

    def orthonormality_defect(self) -> ScalarQuantity:
        """Return the unitless Frobenius norm of X-adjoint SX minus identity.

        Interpret this only for probes intended as an orthonormal frame.
        A zero defect does not qualify S on the orthogonal complement.
        """
        with np.errstate(over="raise", invalid="raise"):
            gram = self.probes.magnitude.conj().T @ self.full.magnitude
            defect = gram - np.eye(gram.shape[0], dtype=np.complex128)
        return ScalarQuantity(magnitude=self._norm(values=defect), unit=Unitless())

    def _norm(self, *, values: Complex128Array) -> float:
        """Scale before the Frobenius reduction to preserve tiny signals."""
        if not np.isfinite(values).all():
            raise FloatingPointError("nonfinite response comparison")
        scale = float(max(np.abs(values.real).max(), np.abs(values.imag).max()))
        if scale == 0.0:
            return 0.0
        # Divide real components to avoid forming a subnormal scale's reciprocal.
        # At least one scaled component is exactly +/-1, even for a tiny block.
        with np.errstate(under="ignore"):
            normalized = values.real / scale + 1j * (values.imag / scale)
        norm = (
            scale
            * complex_matrix_frobenius(tuple(map(tuple, normalized.tolist()))).norm
        )
        if not math.isfinite(norm):
            raise FloatingPointError("nonfinite response norm")
        return norm

    def _discrepancy(
        self, *, actual: ComplexMatrixQuantity, expected: ComplexMatrixQuantity
    ) -> _ResponseDiscrepancy:
        """Keep absolute errors even when a relative comparison is undefined."""
        error = self._norm(values=actual.magnitude - expected.magnitude)
        scale = self._norm(values=expected.magnitude)
        relative = None
        if scale:
            ratio = error / scale
            if not math.isfinite(ratio) or (ratio == 0.0 and error != 0.0):
                raise FloatingPointError("unrepresentable relative discrepancy")
            relative = ScalarQuantity(magnitude=ratio, unit=Unitless())
        return _ResponseDiscrepancy(
            absolute=ScalarQuantity(magnitude=error, unit=Unitless()),
            reference_norm=ScalarQuantity(magnitude=scale, unit=Unitless()),
            relative=relative,
        )


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class QeUltrasoftOverlap:
    """Apply a positive scalar overlap from supplied, consistently ordered factors.

    Parameters
    ----------
    sites
        Nonempty tuple of factors, one per atom in one-based source order.

    Attributes
    ----------
    positive_lower_bound
        Unitless sufficient lower bound for the exact operator defined by the
        input binary64 entries, rounded down. Not a bound on QE factor errors.
    """

    sites: tuple[QeUltrasoftSiteFactors, ...]
    positive_lower_bound: ScalarQuantity = field(init=False)

    def __post_init__(self) -> None:
        """Require common support and a strictly positive sufficient bound."""
        if type(self.sites) is not tuple or any(
            type(site) is not QeUltrasoftSiteFactors for site in self.sites
        ):
            raise TypeError("expected a tuple of QeUltrasoftSiteFactors")
        if not self.sites:
            raise ValueError("missing ultrasoft site factors")
        lower = Fraction(1)
        for index, site in enumerate(self.sites, start=1):
            if site.atom_index != index:
                raise ValueError("expected consecutive source atom order")
            self.sites[0].basis.require_same(other=site.basis)
            lower -= site._negative_bound()
        if lower <= 0:
            raise ValueError("positive overlap not established by the sufficient bound")
        bound = float(lower)
        if Fraction(bound) > lower:
            bound = math.nextafter(bound, 0.0)
        if bound == 0.0:
            raise ValueError("positive overlap bound not representable")
        object.__setattr__(
            self,
            "positive_lower_bound",
            ScalarQuantity(magnitude=bound, unit=Unitless()),
        )

    def execute(
        self, *, basis: QeUltrasoftBasis, probes: ComplexMatrixQuantity
    ) -> QeUltrasoftResponse:
        """Apply X + sum(beta Q beta-adjoint X), refreshing every projection.

        Parameters
        ----------
        basis, probes
            Ordered source basis and a nonempty block of dimensionless complex
            columns. The input and output use the same row and column order.

        Returns
        -------
        QeUltrasoftResponse
            Full action and correction before identity addition. Overflow or
            nonfinite intermediates raise FloatingPointError. No normalization,
            fitting, factor generation or dense overlap assembly occurs.
        """
        self.sites[0].basis.require_same(other=basis)
        basis._check_block(block=probes, name="probes")
        x = probes.magnitude
        correction = np.zeros_like(x)
        with np.errstate(over="raise", invalid="raise", under="raise"):
            for site in self.sites:
                beta = site.projectors.magnitude
                amplitudes = beta.conj().T @ x
                weighted = site.augmentation.magnitude @ amplitudes
                correction += beta @ weighted
                if not all(
                    np.isfinite(block).all()
                    for block in (amplitudes, weighted, correction)
                ):
                    raise FloatingPointError("nonfinite ultrasoft contribution")
            full = x + correction
        return QeUltrasoftResponse(
            basis=basis,
            probes=probes,
            full=ComplexMatrixQuantity(magnitude=full, unit=Unitless()),
            correction=ComplexMatrixQuantity(magnitude=correction, unit=Unitless()),
        )
