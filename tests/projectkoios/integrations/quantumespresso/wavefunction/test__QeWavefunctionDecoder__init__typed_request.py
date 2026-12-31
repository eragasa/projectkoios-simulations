"""Verify QeWavefunctionDecoder request contracts without reading calculator data.

Software verification covers the manifest identity, one-based point number and
PhysKit quantity boundary only. It does not establish native compatibility.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from projectkoios.integrations.quantumespresso.wavefunction import QeWavefunctionDecoder
from projectkoios.physkit.units import PhysicalUnit, ScalarQuantity, Unitless

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeWavefunctionDecoder:
    """Exercise the decoder's constructor with typed requests, without I/O."""

    def test__QeWavefunctionDecoder__init__manifest_identity(self) -> None:
        """Reject a digest of different manifest bytes before inspecting a path."""
        with pytest.raises(ValueError, match="manifest identity mismatch"):
            QeWavefunctionDecoder(
                source_root=Path("unused"),
                manifest_bytes=b"{}",
                manifest_sha256=hashlib.sha256(b"{}\n").hexdigest(),
                point_index=1,
                coordinate_tolerance=ScalarQuantity(
                    magnitude=0.0, unit=PhysicalUnit("1/bohr")
                ),
            )

    @pytest.mark.parametrize(
        ("point", "error"),
        [
            pytest.param(True, TypeError, id="boolean"),
            pytest.param("1", TypeError, id="numeric-text"),
            pytest.param(0, ValueError, id="zero-based"),
            pytest.param(2**31, ValueError, id="signed-header-overflow"),
        ],
    )
    def test__QeWavefunctionDecoder__init__native_point_number(
        self, *, point: int | str, error: type[ValueError] | type[TypeError]
    ) -> None:
        """Reject requests not representable by a positive native point number.

        Parameters
        ----------
        point, error
            Invalid index and the expected failure for its type or range.
        """
        with pytest.raises(error, match="point_index"):
            QeWavefunctionDecoder(
                source_root=Path("unused"),
                manifest_bytes=b"{}",
                manifest_sha256=hashlib.sha256(b"{}").hexdigest(),
                point_index=point,  # type: ignore[arg-type]
                coordinate_tolerance=ScalarQuantity(
                    magnitude=0.0, unit=PhysicalUnit("1/bohr")
                ),
            )

    @pytest.mark.parametrize(
        ("tolerance", "error"),
        [
            pytest.param(0.0, TypeError, id="bare-number"),
            pytest.param(
                ScalarQuantity(magnitude=1.0, unit=Unitless()),
                ValueError,
                id="unitless",
            ),
            pytest.param(
                ScalarQuantity(magnitude=1.0, unit=PhysicalUnit("bohr")),
                ValueError,
                id="length",
            ),
            pytest.param(
                ScalarQuantity(magnitude=1.0, unit=PhysicalUnit("1/angstrom")),
                ValueError,
                id="unconverted-unit",
            ),
            pytest.param(
                ScalarQuantity(magnitude=-1.0, unit=PhysicalUnit("1/bohr")),
                ValueError,
                id="negative-bound",
            ),
        ],
    )
    def test__QeWavefunctionDecoder__init__coordinate_tolerance(
        self,
        *,
        tolerance: ScalarQuantity | float,
        error: type[ValueError] | type[TypeError],
    ) -> None:
        """Require an explicit nonnegative inverse-bohr tolerance without coercion.

        Parameters
        ----------
        tolerance, error
            Invalid quantity and expected type or domain failure.
        """
        with pytest.raises(error, match="coordinate tolerance"):
            QeWavefunctionDecoder(
                source_root=Path("unused"),
                manifest_bytes=b"{}",
                manifest_sha256=hashlib.sha256(b"{}").hexdigest(),
                point_index=1,
                coordinate_tolerance=tolerance,  # type: ignore[arg-type]
            )
