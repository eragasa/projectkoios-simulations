"""Read sealed synthetic ultrasoft attempts, without consulting candidate code."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from struct import iter_unpack, unpack_from
from typing import Literal

import numpy as np

from projectkoios.numerics.numpy.typing import Complex128Array
from projectkoios.physkit.units import ComplexMatrixQuantity

from ._synthetic import _FactorBlock, _quantity, _SyntheticInputs, _SyntheticTrace
from ._transport import (
    _PARTS,
    _PROFILE,
    _array,
    _closed,
    _digest,
    _finish,
    _Manifest,
    _metadata,
    _Plan,
    _Point,
    _Stream,
    _verify,
)
from .comparison import QeUltrasoftProbeObservations, _PointComparison
from .overlap import (
    QeUltrasoftBasis,
    QeUltrasoftOverlap,
    QeUltrasoftResponse,
    QeUltrasoftSiteFactors,
)
from .streaming import QeUltrasoftStreamingComparison


def _complex(data: bytes, *, rows: int) -> Complex128Array:
    """Read column-major pairs independently of the candidate's complex view."""
    values = (
        np.fromiter(
            (complex(a, b) for a, b in iter_unpack("<dd", data)),
            dtype=np.complex128,
            count=len(data) // 16,
        )
        .reshape(-1, rows)
        .T
    )
    if (
        not np.isfinite(values).all()
        or values.astype("<c16").tobytes(order="F") != data
    ):
        raise ValueError("invalid complex observation")
    return values


@dataclass(frozen=True, slots=True, kw_only=True)
class _Receipt:
    """Externally bound synthetic sequence, not an attestation of real events."""

    manifests: tuple[str, ...]
    seal: str
    supervisor: str

    @classmethod
    def decode(cls, *, plan: _Plan, data: bytes, expected: str) -> _Receipt:
        """Require a later release than the two-point candidate seal."""
        rec = _metadata(
            data,
            expected,
            "profile",
            "plan",
            "attempt",
            "supervisor",
            "seal",
            "sealed",
            "released",
            *_PARTS,
        )
        sealed, released = rec["sealed"], rec["released"]
        if (
            rec["profile"] != "synthetic-uspp-receipt/1"
            or rec["plan"] != plan.digest
            or rec["attempt"] != plan.attempt
        ):
            raise ValueError("receipt association differs")
        if (
            type(sealed) is not int
            or type(released) is not int
            or not 0 < sealed < released
        ):
            raise ValueError("reference release must follow candidate seal")
        return cls(
            manifests=tuple(_digest(rec[k]) for k in _PARTS),
            seal=_digest(rec["seal"]),
            supervisor=_digest(rec["supervisor"]),
        )

    def site_digests(self, *, plan: _Plan, data: bytes) -> tuple[tuple[str, str], ...]:
        """Bind both points and both saved-order site identities before disclosure."""
        rec = _metadata(
            data,
            self.seal,
            "profile",
            "plan",
            "attempt",
            "candidate",
            "a_factors",
            "c_actions",
            "sites",
        )
        sites = _array(rec.pop("sites"), 4)
        if rec != {
            "profile": _PROFILE,
            "plan": plan.digest,
            "attempt": plan.attempt,
            "candidate": plan.producers[2],
            "a_factors": self.manifests[0],
            "c_actions": self.manifests[2],
        }:
            raise ValueError("candidate seal association differs")
        result = []
        for i, raw in enumerate(sites):
            site = _closed(raw, "ik", "atom", "projectors", "augmentation")
            if (site["ik"], site["atom"]) != (plan.points[i // 2].ik, 1 + i % 2):
                raise ValueError("sealed site order differs")
            result.append((_digest(site["projectors"]), _digest(site["augmentation"])))
        return tuple(result)


def _reference_sites(
    *, block: _FactorBlock, trace: _SyntheticTrace
) -> tuple[QeUltrasoftSiteFactors, ...]:
    """Read real site matrices and native columns without the candidate importer."""
    n = len(block.basis.miller_indices)
    sites = []
    for i, (atom, data) in enumerate(zip(block.atoms, block.augmentation, strict=True)):
        # Count preceding species and earlier atoms of this species, rather
        # than using the candidate's sorted slice to reconstruct the seal.
        offset = 18 * sum(
            (species, j) < (trace.types[i], i) for j, species in enumerate(trace.types)
        )
        if atom.offset != offset:
            raise ValueError("inconsistent reference atom offset")
        # A native channel occupies a contiguous run of n complex entries.
        projectors = _complex(
            block.projectors[16 * n * offset : 16 * n * (offset + 18)], rows=n
        )
        q = np.array(
            [
                [
                    complex(unpack_from("<d", data, 8 * (r + 18 * c))[0], 0.0)
                    for c in range(18)
                ]
                for r in range(18)
            ],
            dtype=np.complex128,
        )
        if q.real.astype("<f8").tobytes(order="F") != data:
            raise ValueError("lossy augmentation transfer")
        sites.append(
            QeUltrasoftSiteFactors(
                basis=block.basis,
                atom_index=i + 1,
                projectors=_quantity(projectors),
                augmentation=_quantity(q),
                projector_channels=atom.projectors,
                augmentation_channels=atom.augmentation,
            )
        )
    return tuple(sites)


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class _ReferencePoint:
    """Reconstruct the sealed saved-order factors by global rank, not a label join."""

    frame: ComplexMatrixQuantity
    comparison: QeUltrasoftStreamingComparison

    @classmethod
    def bind(
        cls,
        *,
        point: _Point,
        data: bytes,
        original: _FactorBlock,
        instrumented: _FactorBlock,
        trace: _SyntheticTrace,
        digests: tuple[tuple[str, str], ...],
    ) -> _ReferencePoint:
        """Require exact maps, native A/B agreement and both saved-order site seals."""
        n = point.rows
        if (
            original.projectors != instrumented.projectors
            or original.augmentation != instrumented.augmentation
        ):
            raise ValueError("reference factor bytes differ")
        indices = np.array(
            [i for (i,) in iter_unpack("<q", original.global_bytes)], dtype=np.int64
        )
        order = np.argsort(indices)
        labels = np.array(list(iter_unpack("<qqq", data[: 24 * n])), dtype=np.int64)
        if not np.array_equal(original.basis.miller_indices[order], labels):
            raise ValueError("reference global rank disagrees with saved labels")
        saved = QeUltrasoftBasis(
            source_id=original.basis.source_id,
            point_index=point.ik,
            miller_indices=labels,
        )
        frame = _complex(data[24 * n :], rows=n)
        if not np.all(np.any(frame, axis=0)):
            raise ValueError("empty observed band")
        a = _reference_sites(block=original, trace=trace)
        b = _reference_sites(block=instrumented, trace=trace)
        sites = []
        for site, (beta_sha, q_sha) in zip(a, digests, strict=True):
            beta = site.projectors.magnitude[order]
            _verify(
                data=beta.astype("<c16").tobytes(order="F"),
                expected=beta_sha,
                size=16 * n * 18,
            )
            _verify(
                data=original.augmentation[site.atom_index - 1],
                expected=q_sha,
                size=8 * 18 * 18,
            )
            sites.append(
                QeUltrasoftSiteFactors(
                    basis=saved,
                    atom_index=site.atom_index,
                    projectors=_quantity(beta),
                    augmentation=site.augmentation,
                    projector_channels=site.projector_channels,
                    augmentation_channels=site.augmentation_channels,
                )
            )
        comparison = QeUltrasoftStreamingComparison(
            candidate_overlap=QeUltrasoftOverlap(sites=tuple(sites)),
            original_sites=a,
            instrumented_sites=b,
            global_indices=indices,
        )
        return cls(frame=_quantity(frame), comparison=comparison)

    def blocks(
        self,
        *,
        point: _Point,
        c: Iterator[bytes],
        a: Iterator[bytes],
        b: Iterator[bytes],
    ) -> Iterator[QeUltrasoftProbeObservations]:
        """Read a tile; the comparator independently reconstructs probe bytes."""

        def matrix(data: bytes) -> ComplexMatrixQuantity:
            return _quantity(_complex(data, rows=point.rows))

        for digest, width in zip(point.probes, point.widths, strict=True):
            raw = next(c)
            _verify(data=raw, expected=digest, size=16 * point.rows * width)
            candidate = QeUltrasoftResponse(
                basis=self.comparison.candidate_overlap.sites[0].basis,
                probes=matrix(raw),
                full=matrix(next(c)),
                correction=matrix(next(c)),
            )
            yield QeUltrasoftProbeObservations(
                original_probes=matrix(next(a)),
                original_full=matrix(next(a)),
                instrumented=QeUltrasoftResponse(
                    basis=self.comparison.instrumented_sites[0].basis,
                    probes=matrix(next(b)),
                    full=matrix(next(b)),
                    correction=matrix(next(b)),
                ),
                candidate=candidate,
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class _AttemptComparison:
    """Both provisional point results, released only after all five trailers."""

    plan_sha256: str
    receipt_sha256: str
    supervisor_sha256: str
    seal_sha256: str
    manifest_sha256: tuple[str, ...]
    points: tuple[_PointComparison, ...]

    @property
    def outcome(self) -> Literal["fail", "unresolved", "pass"]:
        """A failure dominates uncertainty and neither point can rescue the other."""
        outcomes = {point.outcome for point in self.points}
        if "fail" in outcomes:
            return "fail"
        return "unresolved" if "unresolved" in outcomes else "pass"


@dataclass(frozen=True, slots=True, kw_only=True)
class QeUltrasoftObservationReader(_SyntheticInputs):
    """Compare a sealed synthetic attempt, never a native state or executable.

    Parameters
    ----------
    plan, plan_sha256, source, saved_points
        Exact synthetic plan, external digest, source and two saved buffers
        as for QeUltrasoftFactorImporter. Not candidate-decoded arrays.
    receipt, receipt_sha256
        Synthetic supervisor record bytes and separately trusted digest.
        Recorded event order is checked, not actual process isolation.
    """

    receipt: bytes = field(repr=False)
    receipt_sha256: str
    _receipt: _Receipt = field(init=False, repr=False)

    def __post_init__(self) -> None:
        """Require trusted bindings before consuming any observations."""
        _SyntheticInputs.__post_init__(self)
        receipt = _Receipt.decode(
            plan=self._plan, data=self.receipt, expected=self.receipt_sha256
        )
        object.__setattr__(self, "_receipt", receipt)

    def execute(
        self, *, seal: bytes, manifests: tuple[bytes, ...], streams: tuple[_Stream, ...]
    ) -> _AttemptComparison:
        """Verify all inventories before reading factors or exposing a point result.

        Parameters
        ----------
        seal
            Candidate binding to A factors, C actions and four ordered sites.
        manifests, streams
            Five metadata buffers and five caller-owned keyed byte iterables
            in A-factors, B-factors, C-actions, A-actions, B-actions order.

        Returns
        -------
        _AttemptComparison
            Immutable identities and both unitless point diagnostics. No
            response is regenerated. A numerical failure is a result.

        Raises
        ------
        ValueError
            Invalid metadata, transport, association or unavailable positivity.
            Source errors propagate; an interrupted stream gives no result.
        """
        plan, trace, receipt = self._plan, self._trace, self._receipt
        sites = receipt.site_digests(plan=plan, data=seal)
        if (
            type(manifests) is not tuple
            or type(streams) is not tuple
            or len(manifests) != 5
            or len(streams) != 5
        ):
            raise ValueError("expected five observation parts")
        a_hash, b_hash = receipt.manifests[:2]
        parents = ((), (), (a_hash,), (a_hash,), (b_hash,))
        inventories = tuple(
            _Manifest.decode(
                plan=plan,
                index=i,
                data=data,
                expected=receipt.manifests[i],
                parents=parents[i],
            )
            for i, data in enumerate(manifests)
        )
        # A shared cursor can yield interleaved keys in just the order we
        # request them, then falsely satisfy all five exhaustion checks.
        cursors = tuple(iter(source) for source in streams)
        if len({id(cursor) for cursor in cursors}) != len(inventories):
            raise ValueError("aliased observation streams")
        fa, fb, c, a, b = (
            inventory.read(stream=cursor)
            for inventory, cursor in zip(inventories, cursors, strict=True)
        )
        points = []
        cell: bytes | None = None
        for i, point in enumerate(plan.points):
            original = _FactorBlock.read(plan=plan, trace=trace, position=i, stream=fa)
            instrumented = _FactorBlock.read(
                plan=plan, trace=trace, position=i, stream=fb
            )
            if cell is not None and original.cell != cell:
                raise ValueError("points have different cells")
            cell = original.cell
            points.append(
                _ReferencePoint.bind(
                    point=point,
                    data=self.saved_points[i],
                    original=original,
                    instrumented=instrumented,
                    trace=trace,
                    digests=sites[2 * i : 2 * i + 2],
                )
            )
        _finish(fa)
        _finish(fb)
        results = tuple(
            ref.comparison.execute(
                saved_bands=ref.frame,
                observations=ref.blocks(point=point, c=c, a=a, b=b),
            )
            for ref, point in zip(points, plan.points, strict=True)
        )
        for stream in (c, a, b):
            _finish(stream)
        return _AttemptComparison(
            plan_sha256=plan.digest,
            receipt_sha256=self.receipt_sha256,
            supervisor_sha256=receipt.supervisor,
            seal_sha256=receipt.seal,
            manifest_sha256=receipt.manifests,
            points=results,
        )
