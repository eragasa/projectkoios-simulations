"""Check A-only site recovery and discriminating faults on invented inputs."""

from __future__ import annotations

from struct import pack

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.factor_import import (
    QeUltrasoftFactorImporter,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

from ..resources.observations import SyntheticAttempt, digest, synthetic_attempt

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftFactorImporter:
    """Check that A-only import preserves row, channel and source atom identity."""

    def _importer(self, *, attempt: SyntheticAttempt) -> QeUltrasoftFactorImporter:
        return QeUltrasoftFactorImporter(
            plan=attempt.plan,
            plan_sha256=digest(attempt.plan),
            source=attempt.source,
            saved_points=attempt.saved,
        )

    def test__QeUltrasoftFactorImporter__execute__source_atom_order(self) -> None:
        """Exercise C with only the A factors, before consulting expected responses."""
        attempt = synthetic_attempt()
        manifest = attempt.manifests[0]
        points = self._importer(attempt=attempt).execute(
            manifest=manifest,
            manifest_sha256=digest(manifest),
            payloads=iter(attempt.streams[0]),
        )
        for point, ik, n in zip(points, (7, 3), (24, 33), strict=True):
            first, second = point.overlap.sites
            assert first.basis.source_id == digest(attempt.plan)
            assert first.basis.point_index == ik
            np.testing.assert_array_equal(
                first.basis.miller_indices[:, 0], np.arange(n)
            )
            np.testing.assert_array_equal(
                point.saved_bands.magnitude, np.eye(n)[:, 2:22] / 2
            )
            for i, site in enumerate((first, second)):
                assert site.atom_index == i + 1
                assert (
                    site.projector_channels
                    == site.augmentation_channels
                    == tuple(range(1, 19))
                )
                expected = np.zeros((n, 18), dtype=np.complex128)
                expected[2 + 10 * i : 12 + 10 * i, :10] = np.eye(10)
                expected[i, 10:] = 1
                expected[-1 - i, 10:] = (1j, -1j)[i]
                assert site.projectors.magnitude.tobytes() == expected.tobytes()
                np.testing.assert_array_equal(
                    site.augmentation.magnitude,
                    np.diag([3.0] * 10 + [(1 / 16, 1 / 8)[i]] * 8),
                )
                assert not site.projectors.magnitude.flags.writeable
                assert not site.augmentation.magnitude.flags.writeable
            pair = np.zeros((n, 2), dtype=np.complex128)
            pair[0, 0] = pair[1, 1] = 1
            pair[-1, 0] = 1j
            pair[-2, 1] = -1j
            response = point.overlap.execute(
                basis=first.basis,
                probes=ComplexMatrixQuantity(magnitude=pair, unit=Unitless()),
            )
            np.testing.assert_array_equal(response.correction.magnitude, pair * [1, 2])
            np.testing.assert_array_equal(response.full.magnitude, pair * [2, 3])

    @pytest.mark.parametrize(
        ("role", "message"),
        [
            ("mill", "Miller support"),
            ("global", "global rank"),
            ("igk", "igk indices"),
            ("atoms", "offset"),
            ("vkb-axis", "channel"),
            ("qq-row", "channel"),
            ("qq-column", "channel"),
            ("xk", "point kind"),
            ("tau", "site contrast"),
            ("omega", "cell scale"),
            ("qq-1", "Hermitian"),
            ("vkb", "finite"),
        ],
        ids=[
            "unknown-triple",
            "wrong-permutation",
            "repeated-local",
            "species-offset",
            "projector-axis",
            "row-axis",
            "column-axis",
            "zero-at-second",
            "integer-turn",
            "zero-volume",
            "asymmetric-site",
            "nonfinite-projector",
        ],
    )
    def test__QeUltrasoftFactorImporter__execute__reject_rebound_fault(
        self, *, role: str, message: str
    ) -> None:
        def fault(part: str, ik: int, block: int, name: str, data: bytes) -> bytes:
            if ik != 3 or role != name:
                return data
            if name == "mill":
                return pack("<q", 444) + data[8:]
            if name == "global":
                return data[8:16] + data[:8] + data[16:]
            if name == "igk":
                return data[8:16] + data[8:]
            if name == "atoms":
                return data[:16] + pack("<q", 0) + data[24:]
            if name in ("vkb-axis", "qq-row", "qq-column"):
                # Swap two identical l=2 runs with distinct radial ordinal.
                return data[:192] + data[312:432] + data[192:312] + data[432:]
            if name == "qq-1":
                return data[:8] + pack("<d", 0.125) + data[16:]
            if name == "vkb":
                return pack("<d", float("inf")) + data[8:]
            return bytes(len(data))

        attempt = synthetic_attempt(change=fault)
        manifest = attempt.manifests[0]
        with pytest.raises(ValueError, match=message):
            self._importer(attempt=attempt).execute(
                manifest=manifest,
                manifest_sha256=digest(manifest),
                payloads=attempt.streams[0],
            )

    @pytest.mark.parametrize(
        ("ranks", "reason"),
        [
            pytest.param(
                (40, 20, 10, 30),
                "Miller join disagrees with global rank",
                id="equal-saved-rows-exchanged",
            ),
            pytest.param(
                (40, 10, 10, 30), "invalid global indices", id="duplicate-global-rank"
            ),
        ],
    )
    def test__QeUltrasoftFactorImporter__execute__ambiguous_rows(
        self, *, ranks: tuple[int, int, int, int], reason: str
    ) -> None:
        """Reject an invalid A map even when coefficients cannot expose the fault.

        Parameters
        ----------
        ranks
            Replacement for the four leading global indices at the 33-row point.
            Native rows two and three map to distinct saved labels one and two.
        reason
            Required rejection of the label join or of a non-injective inventory.
        """

        def change(part: str, ik: int, block: int, role: str, data: bytes) -> bytes:
            """Rebind A's index trace without moving its Miller triples."""
            if (part, ik, role) != ("A-factors", 3, "global"):
                return data
            assert data[:32] == pack("<4q", 40, 10, 20, 30)
            return pack("<4q", *ranks) + data[32:]

        attempt: SyntheticAttempt = synthetic_attempt(change=change)
        saved: bytes = attempt.saved[1]
        assert saved[:24] != saved[24:48]
        # After the triples, every band starts with two identical complex zeros.
        for start in range(33 * 24, len(saved), 33 * 16):
            assert saved[start : start + 32] == bytes(32)
        manifest: bytes = attempt.manifests[0]
        importer: QeUltrasoftFactorImporter = self._importer(attempt=attempt)
        with pytest.raises(ValueError, match=f"^{reason}$"):
            importer.execute(
                manifest=manifest,
                manifest_sha256=digest(manifest),
                payloads=attempt.streams[0],
            )

    def test__QeUltrasoftFactorImporter__execute__wrong_build(self) -> None:
        attempt = synthetic_attempt()
        manifest = attempt.manifests[1]
        with pytest.raises(ValueError, match="manifest association"):
            self._importer(attempt=attempt).execute(
                manifest=manifest,
                manifest_sha256=digest(manifest),
                payloads=attempt.streams[1],
            )
