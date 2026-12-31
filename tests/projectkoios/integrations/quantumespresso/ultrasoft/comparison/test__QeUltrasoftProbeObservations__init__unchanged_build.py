"""The instrumented observation must preserve the original input and full action."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftProbeObservations,
)
from projectkoios.physkit.units import PhysicalUnit

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftProbeObservations:
    """Numerical closeness cannot substitute for unchanged bytes."""

    @pytest.mark.parametrize(
        "change", ["input", "full"], ids=["signed-zero-input", "signed-zero-output"]
    )
    def test__QeUltrasoftProbeObservations__init__signed_zero(
        self,
        *,
        observations: tuple[QeUltrasoftProbeObservations, ...],
        change: str,
    ) -> None:
        """An otherwise invisible sign change prevents comparison."""
        block = observations[0]
        quantity = block.original_probes if change == "input" else block.original_full
        altered = quantity.magnitude.copy()
        altered.imag[0, 0] = -altered.imag[0, 0]
        assert np.array_equal(altered, quantity.magnitude)
        with pytest.raises(ValueError, match="instrumentation changed"):
            if change == "input":
                replace(block, original_probes=replace(quantity, magnitude=altered))
            else:
                replace(block, original_full=replace(quantity, magnitude=altered))

    def test__QeUltrasoftProbeObservations__init__unchanged_bytes_wrong_unit(
        self,
        *,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """Even matching output bytes cannot carry a length unit."""
        block = observations[0]
        with pytest.raises(TypeError, match="unitless original"):
            replace(
                block,
                original_full=replace(block.original_full, unit=PhysicalUnit("bohr")),
            )

    def test__QeUltrasoftProbeObservations__init__unchanged_bytes_wrong_shape(
        self,
        *,
        observations: tuple[QeUltrasoftProbeObservations, ...],
    ) -> None:
        """A different traversal contract with the same byte count must stop."""
        block = observations[0]
        with pytest.raises(ValueError, match="changed full response"):
            replace(
                block,
                original_full=replace(
                    block.original_full,
                    magnitude=block.original_full.magnitude.reshape(2, 6),
                ),
            )
