"""Source, global-index rank, Miller join and channel failures are distinct."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftReferenceComparison,
)
from projectkoios.numerics.numpy.typing import Int64Array

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftReferenceComparison:
    """Compare reference and packed order before arithmetic."""

    def test__QeUltrasoftReferenceComparison__init__immutable_gapped_indices(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
    ) -> None:
        """Distances between occupied global indices have no packing meaning."""
        indices = np.array([20, 88, 3, 7, 11, 12], dtype=np.int64)
        other = replace(comparison, global_indices=indices)
        indices[:] = 0
        assert other.global_indices.tolist() == [20, 88, 3, 7, 11, 12]
        with pytest.raises(ValueError):
            other.global_indices.setflags(write=True)

    @pytest.mark.parametrize(
        "indices",
        [
            pytest.param(
                np.array([20, 88, 3, 7, 7, 12], dtype=np.int64), id="duplicate"
            ),
            pytest.param(np.array([20, 88, 0, 7, 11, 12], dtype=np.int64), id="zero"),
            pytest.param(
                np.array([20, 88, -2, 7, 11, 12], dtype=np.int64), id="negative"
            ),
            pytest.param(np.ones((6, 1), dtype=np.int64), id="column-matrix"),
            pytest.param(np.arange(5, dtype=np.int64), id="missing-row"),
        ],
    )
    def test__QeUltrasoftReferenceComparison__init__invalid_indices(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        indices: Int64Array,
    ) -> None:
        """A valid Miller support cannot supply a missing global index."""
        with pytest.raises(ValueError, match="distinct positive"):
            replace(comparison, global_indices=indices)

    @pytest.mark.parametrize("dtype", ["bool", "str", "float64", "int32"])
    def test__QeUltrasoftReferenceComparison__init__no_index_coercion(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        dtype: str,
    ) -> None:
        """No casts from other numerical representations or strings."""
        with pytest.raises(TypeError, match="int64"):
            replace(comparison, global_indices=comparison.global_indices.astype(dtype))

    def test__QeUltrasoftReferenceComparison__init__rank_disagreement(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
    ) -> None:
        """One swap preserves the occupied set but changes packed indices."""
        swapped = comparison.global_indices.copy()
        swapped[[0, 1]] = swapped[[1, 0]]
        with pytest.raises(ValueError, match="packed global order"):
            replace(comparison, global_indices=swapped)

    @pytest.mark.parametrize("fault", ["source", "point", "Miller"])
    def test__QeUltrasoftReferenceComparison__init__unrelated_reference(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        fault: str,
    ) -> None:
        """Reject unrelated sources, points or partial Miller intersections."""
        first, second = comparison.original_sites
        basis = first.basis
        if fault == "source":
            basis = replace(basis, source_id="different")
        elif fault == "point":
            basis = replace(basis, point_index=4)
        else:
            labels = basis.miller_indices.copy()
            labels[0, 2] += 1
            basis = replace(basis, miller_indices=labels)
        with pytest.raises(ValueError, match="source or point|Miller support"):
            replace(comparison, original_sites=(replace(first, basis=basis), second))

    @pytest.mark.parametrize("fault", ["atom", "channel", "projector", "augmentation"])
    def test__QeUltrasoftReferenceComparison__init__changed_site(
        self,
        *,
        comparison: QeUltrasoftReferenceComparison,
        fault: str,
    ) -> None:
        """Reject changed metadata even for channels with equal diagonal weights."""
        first, second = comparison.instrumented_sites
        if fault == "atom":
            first = replace(first, atom_index=2)
        elif fault == "channel":
            first = replace(
                first, projector_channels=(2, 1), augmentation_channels=(2, 1)
            )
        elif fault == "projector":
            p = first.projectors
            first = replace(
                first, projectors=replace(p, magnitude=p.magnitude[:, ::-1])
            )
        else:
            q = first.augmentation
            first = replace(first, augmentation=replace(q, magnitude=2 * q.magnitude))
        with pytest.raises(ValueError, match="factor bytes"):
            replace(comparison, instrumented_sites=(first, second))
