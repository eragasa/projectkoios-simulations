"""Compare independently supplied synthetic scalar ultrasoft point observations."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from fractions import Fraction
from typing import ClassVar, Literal

import numpy as np

from projectkoios.numerics.numpy.typing import Complex128Array, Int64Array
from projectkoios.numerics.numpy.validation import immutable_int64_array
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

from ._adjudication import (
    _ActionColumns,
    _Check,
    _columns,
    _OverlapOracle,
)
from ._point import _PointChecks
from .overlap import QeUltrasoftOverlap, QeUltrasoftResponse, QeUltrasoftSiteFactors


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class QeUltrasoftProbeObservations:
    """Bind both synthetic builds to one input block and unchanged full output.

    Parameters
    ----------
    original_probes, original_full
        Build A inputs and full output in the same declared reference order as
        build B. Finite, unitless complex128 matrices, identical bit for bit
        to B's inputs and full output. A supplies no correction.
    instrumented, candidate
        Build B in reference order and the independently supplied candidate in
        saved order. Each includes a separately observed correction.
    """

    original_probes: ComplexMatrixQuantity
    original_full: ComplexMatrixQuantity
    instrumented: QeUltrasoftResponse
    candidate: QeUltrasoftResponse

    def __post_init__(self) -> None:
        if (
            type(self.instrumented) is not QeUltrasoftResponse
            or type(self.candidate) is not QeUltrasoftResponse
        ):
            raise TypeError("expected instrumented and candidate responses")
        for name, a, b in (
            ("probes", self.original_probes, self.instrumented.probes),
            ("full response", self.original_full, self.instrumented.full),
        ):
            if type(a) is not ComplexMatrixQuantity or type(a.unit) is not Unitless:
                raise TypeError("expected unitless original observations")
            if (
                a.magnitude.shape != b.magnitude.shape
                or a.magnitude.tobytes() != b.magnitude.tobytes()
            ):
                raise ValueError(f"instrumentation changed {name}")


@dataclass(frozen=True, slots=True, kw_only=True)
class _PointComparison:
    """All numerical checks, never a certificate of a native point or build."""

    source_id: str
    point_index: int
    checks: tuple[_Check, ...]

    @property
    def outcome(self) -> Literal["pass", "fail", "unresolved"]:
        outcomes = {check.outcome for check in self.checks}
        if "fail" in outcomes:
            return "fail"
        return "unresolved" if "unresolved" in outcomes else "pass"


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class _PointAssociation:
    """Exact factor and probe identity checks shared by both synthetic paths."""

    _row_limit: ClassVar[int]

    candidate_overlap: QeUltrasoftOverlap
    original_sites: tuple[QeUltrasoftSiteFactors, ...]
    instrumented_sites: tuple[QeUltrasoftSiteFactors, ...]
    global_indices: Int64Array
    _order: tuple[int, ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if type(self.candidate_overlap) is not QeUltrasoftOverlap:
            raise TypeError("expected a supplied-factor overlap")
        sites = self.candidate_overlap.sites
        for reference in (self.original_sites, self.instrumented_sites):
            if type(reference) is not tuple or any(
                type(site) is not QeUltrasoftSiteFactors for site in reference
            ):
                raise TypeError("expected a tuple of site factors")
            if len(reference) != len(sites) or not 1 <= len(sites) <= 2:
                raise ValueError("expected one or two matching sites")
        saved = sites[0].basis
        native = self.original_sites[0].basis
        n = len(saved.miller_indices)
        if not 4 <= n <= self._row_limit or len(native.miller_indices) != n:
            raise ValueError(f"expected 4 to {self._row_limit} matching rows")
        if (saved.source_id, saved.point_index) != (
            native.source_id,
            native.point_index,
        ):
            raise ValueError("reference source or point differs")
        indices = immutable_int64_array(self.global_indices, "global indices")
        if (
            indices.shape != (n,)
            or np.any(indices <= 0)
            or len(set(indices.tolist())) != n
        ):
            raise ValueError("expected one distinct positive global index per row")
        positions = {tuple(row): i for i, row in enumerate(native.miller_indices)}
        try:
            order = tuple(positions[tuple(row)] for row in saved.miller_indices)
        except KeyError as exc:
            raise ValueError("reference Miller support differs") from exc
        if order != tuple(sorted(range(n), key=lambda i: int(indices[i]))):
            raise ValueError("Miller join disagrees with packed global order")
        object.__setattr__(self, "global_indices", indices)
        object.__setattr__(self, "_order", order)
        for candidate, a, b in zip(
            sites, self.original_sites, self.instrumented_sites, strict=True
        ):
            if len(candidate.projector_channels) > 18 or np.any(
                candidate.augmentation.magnitude.imag
            ):
                raise ValueError("expected at most 18 channels and real augmentation")
            for site in (a, b):
                native.require_same(other=site.basis)
                if (
                    site.atom_index != candidate.atom_index
                    or site.projector_channels != candidate.projector_channels
                    or site.augmentation.magnitude.tobytes()
                    != candidate.augmentation.magnitude.tobytes()
                    or site.projectors.magnitude[list(order)].tobytes()
                    != candidate.projectors.magnitude.tobytes()
                ):
                    raise ValueError("site, channels or factor bytes differ")

    def _schedule(
        self, *, saved_bands: ComplexMatrixQuantity
    ) -> Iterator[Complex128Array]:
        n = len(self._order)
        if (
            type(saved_bands) is not ComplexMatrixQuantity
            or type(saved_bands.unit) is not Unitless
        ):
            raise TypeError("expected unitless saved bands")
        frame = saved_bands.magnitude
        if frame.shape[0] != n or not 2 <= frame.shape[1] <= min(20, n - 1):
            raise ValueError("expected 2 to 20 saved bands with room outside the frame")
        yield frame
        first = np.zeros((n, 1), dtype=np.complex128)
        first[0, 0] = 1
        yield first
        pair = np.zeros((n, 2), dtype=np.complex128)
        pair[0, 0] = pair[1, 1] = 1
        pair.imag[-1, 0], pair.imag[-2, 1] = 1.0, -1.0
        yield pair
        yield first
        for start in range(0, n, 16):
            tile = np.zeros((n, min(16, n - start)), dtype=np.complex128)
            np.fill_diagonal(tile[start:], 1)
            yield tile
        rotated = frame.copy()
        rotated[:, 0].real, rotated[:, 0].imag = -frame[:, 1].imag, frame[:, 1].real
        rotated[:, 1].real, rotated[:, 1].imag = frame[:, 0].imag, -frame[:, 0].real
        yield rotated

    def _verified_blocks(
        self,
        *,
        saved_bands: ComplexMatrixQuantity,
        observations: Iterable[QeUltrasoftProbeObservations],
    ) -> Iterator[QeUltrasoftProbeObservations]:
        stream = iter(observations)
        repeated: tuple[bytes, ...] = ()
        for index, expected in enumerate(self._schedule(saved_bands=saved_bands), 1):
            try:
                block = next(stream)
            except StopIteration as exc:
                raise ValueError("incomplete or extra probe blocks") from exc
            self._require_probe(expected=expected, block=block)
            if index in (2, 4):
                payload = tuple(
                    matrix.magnitude.tobytes()
                    for response in (block.candidate, block.instrumented)
                    for matrix in (response.full, response.correction)
                )
                if repeated and payload != repeated:
                    raise ValueError("repeated coordinate response changed")
                repeated = payload
            yield block
        try:
            next(stream)
        except StopIteration:
            return
        raise ValueError("incomplete or extra probe blocks")

    def _require_probe(
        self, *, expected: Complex128Array, block: QeUltrasoftProbeObservations
    ) -> None:
        if type(block) is not QeUltrasoftProbeObservations:
            raise TypeError("expected probe observations")
        c, r = block.candidate, block.instrumented
        self.candidate_overlap.sites[0].basis.require_same(other=c.basis)
        self.original_sites[0].basis.require_same(other=r.basis)
        order = list(self._order)
        if (
            c.probes.magnitude.tobytes() != expected.tobytes()
            or r.probes.magnitude[order].tobytes() != expected.tobytes()
        ):
            raise ValueError("probe bytes or schedule differ")


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class QeUltrasoftReferenceComparison(_PointAssociation):
    """Adjudicate one complete small synthetic point, not a native QE state.

    Parameters
    ----------
    candidate_overlap
        Positive supplied-factor action in saved order. Its action method is
        not used in the independent calculation.
    original_sites, instrumented_sites
        One or two site records in reference order for each build, up to 18
        channels per site, real augmentation, unchanged normalization.
    global_indices
        Distinct positive int64 global indices for the 4 to 32 reference rows.
        Their ranks must reproduce the independent Miller join exactly.
    """

    _row_limit: ClassVar[int] = 32

    def _correlate(self, *, block: QeUltrasoftProbeObservations) -> _ActionColumns:
        c, r = block.candidate, block.instrumented
        order = list(self._order)
        return _ActionColumns(
            probes=_columns(c.probes.magnitude),
            candidate_full=_columns(c.full.magnitude),
            candidate_correction=_columns(c.correction.magnitude),
            reference_full=_columns(block.original_full.magnitude[order]),
            reference_correction=_columns(r.correction.magnitude[order]),
        )

    def execute(
        self,
        *,
        saved_bands: ComplexMatrixQuantity,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> _PointComparison:
        """Check all probe identities before calculating any numerical verdict.

        Parameters
        ----------
        saved_bands
            Independently supplied unitless complex128 frame in saved order,
            with 2 to 20 columns and fewer columns than basis rows.
        observations
            Exact schedule: frame, first coordinate, complex pair, repeated
            coordinate, coordinate sweep in blocks of 16, phased frame.

        Returns
        -------
        _PointComparison
            Immutable unitless squared rational diagnostics and three-way
            outcomes. No binary64 conversion of squared errors or thresholds.
            Missing or malformed evidence raises rather than returning a pass.
        """
        if type(observations) is not tuple:
            raise TypeError("expected a tuple of probe observations")
        if len(observations) != 5 + (len(self._order) + 15) // 16:
            raise ValueError("incomplete or extra probe blocks")
        blocks = tuple(
            self._correlate(block=block)
            for block in self._verified_blocks(
                saved_bands=saved_bands, observations=observations
            )
        )
        oracle = _OverlapOracle.expand(sites=self.original_sites, order=self._order)
        checks: list[_Check] = []
        for i, block in enumerate(blocks, 1):
            checks.extend(oracle.checks(block=i, observations=block))
        checks.extend(
            _PointChecks(
                oracle=oracle,
                blocks=blocks,
                lower_bound=Fraction(
                    self.candidate_overlap.positive_lower_bound.magnitude
                ),
            ).execute()
        )
        basis = self.candidate_overlap.sites[0].basis
        return _PointComparison(
            source_id=basis.source_id,
            point_index=basis.point_index,
            checks=tuple(checks),
        )
