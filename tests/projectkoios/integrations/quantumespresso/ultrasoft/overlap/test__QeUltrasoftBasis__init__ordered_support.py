"""Verify QeUltrasoftBasis label storage, not a native point identity."""

from __future__ import annotations

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import QeUltrasoftBasis
from projectkoios.numerics.numpy.typing import Int64Array

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftBasis:
    """Exercise ordered integer labels at the public constructor."""

    def test__QeUltrasoftBasis__init__immutable_copy(self) -> None:
        """Preserve signed caller order after the input array is changed."""
        rows = np.array([[2, -3, 0], [0, 0, 0]], dtype=np.int64)
        basis = QeUltrasoftBasis(source_id="test", point_index=1, miller_indices=rows)
        rows[:] = 9
        np.testing.assert_array_equal(
            basis.miller_indices,
            np.array([[2, -3, 0], [0, 0, 0]], dtype=np.int64),
            strict=True,
        )
        with pytest.raises(ValueError, match="WRITEABLE"):
            basis.miller_indices.setflags(write=True)

    @pytest.mark.parametrize(
        ("indices", "message"),
        [
            pytest.param(
                np.zeros((2, 3), dtype=np.int64), "duplicate", id="repeated-row"
            ),
            pytest.param(np.zeros((0, 3), dtype=np.int64), "nonempty", id="empty"),
            pytest.param(
                np.zeros((1, 2), dtype=np.int64), "triples", id="missing-axis"
            ),
        ],
    )
    def test__QeUltrasoftBasis__init__invalid_support(
        self, *, indices: Int64Array, message: str
    ) -> None:
        """Reject ambiguous or incomplete basis declarations.

        Parameters
        ----------
        indices, message
            Malformed Miller array and expected rejection.
        """
        with pytest.raises(ValueError, match=message):
            QeUltrasoftBasis(source_id="test", point_index=1, miller_indices=indices)

    def test__QeUltrasoftBasis__init__boolean_point(self) -> None:
        """Do not interpret a Boolean as the first point."""
        with pytest.raises(TypeError, match="point_index"):
            QeUltrasoftBasis(
                source_id="test",
                point_index=True,
                miller_indices=np.zeros((1, 3), dtype=np.int64),
            )
