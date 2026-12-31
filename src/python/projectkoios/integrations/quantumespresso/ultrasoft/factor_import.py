"""Import synthetic build A factors in saved order, without response access."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from projectkoios.physkit.units import ComplexMatrixQuantity

from ._synthetic import _FactorBlock, _quantity, _SyntheticInputs
from ._transport import _finish, _Manifest, _Stream
from .overlap import QeUltrasoftBasis, QeUltrasoftOverlap


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class _ImportedPoint:
    """Positive represented overlap and unmodified synthetic saved columns."""

    overlap: QeUltrasoftOverlap
    saved_bands: ComplexMatrixQuantity


@dataclass(frozen=True, slots=True, kw_only=True)
class QeUltrasoftFactorImporter(_SyntheticInputs):
    """Import two invented points, independently of the reference responses.

    Parameters
    ----------
    plan, plan_sha256
        Closed observation plan bytes and independently supplied lowercase digest.
    source
        Synthetic type, radial and row trace bytes bound by the plan.
    saved_points
        Two immutable synthetic buffers in selection order: signed little-endian
        int64 triples then 20 band-major complex128 columns (dimensionless).
        Not QE files. All dimensions are bounded by the transport profile.
    """

    def execute(
        self, *, manifest: bytes, manifest_sha256: str, payloads: _Stream
    ) -> tuple[_ImportedPoint, ...]:
        """Require the isolated A factor part and consume it exactly once.

        Parameters
        ----------
        manifest, manifest_sha256
            Exact A factor metadata and its separate trusted digest.
        payloads
            Ordered pairs of (plan, part, point, block, role) key and bytes.

        Returns
        -------
        tuple
            Two immutable saved-order points. No responses are evaluated.

        Raises
        ------
        ValueError
            Invalid identity, representation, ordering or unresolved positivity.
        """
        plan, trace = self._plan, self._trace
        inventory = _Manifest.decode(
            plan=plan, index=0, data=manifest, expected=manifest_sha256, parents=()
        )
        stream = inventory.read(stream=iter(payloads))
        points = []
        cell: bytes | None = None
        for position, point in enumerate(plan.points):
            block = _FactorBlock.read(
                plan=plan, trace=trace, position=position, stream=stream
            )
            if cell is not None and block.cell != cell:
                raise ValueError("points have different cells")
            cell = block.cell
            n = point.rows
            data = self.saved_points[position]
            labels = (
                np.frombuffer(data, dtype="<i8", count=3 * n)
                .reshape(n, 3)
                .astype(np.int64, copy=False)
            )
            basis = QeUltrasoftBasis(
                source_id=plan.digest, point_index=point.ik, miller_indices=labels
            )
            frame = np.frombuffer(data, dtype="<c16", offset=24 * n).reshape(
                n, 20, order="F"
            )
            if not np.all(np.any(frame, axis=0)):
                raise ValueError("empty synthetic band")
            lookup = {tuple(row): i for i, row in enumerate(block.basis.miller_indices)}
            try:
                order = [lookup[tuple(row)] for row in labels]
            except KeyError as exc:
                raise ValueError("saved Miller support differs") from exc
            g = np.frombuffer(block.global_bytes, dtype="<i8")[order]
            if not np.all(g[1:] > g[:-1]):
                raise ValueError("Miller join disagrees with global rank")
            native = np.frombuffer(block.projectors, dtype="<c16").reshape(
                n, 36, order="F"
            )
            beta = native[order]
            if (
                beta[np.argsort(order)].astype("<c16").tobytes(order="F")
                != block.projectors
            ):
                raise ValueError("lossy projector transfer")
            sites = block.sites(basis=basis, beta=beta)
            points.append(
                _ImportedPoint(
                    overlap=QeUltrasoftOverlap(sites=sites),
                    saved_bands=_quantity(frame),
                )
            )
        _finish(stream)
        return tuple(points)
