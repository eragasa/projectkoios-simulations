"""Adjudicate both invented points independently of candidate execution."""

from __future__ import annotations

import json
from struct import pack

import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.factor_import import (
    QeUltrasoftFactorImporter,
)
from projectkoios.integrations.quantumespresso.ultrasoft.observation_reader import (
    QeUltrasoftObservationReader,
)
from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftOverlap,
)
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

from ..resources.observations import (
    Payload,
    SyntheticAttempt,
    digest,
    probes_for_rows,
    synthetic_attempt,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftObservationReader:
    """Check both recorded points against sealed inputs and analytic responses."""

    def _reader(self, *, attempt: SyntheticAttempt) -> QeUltrasoftObservationReader:
        return QeUltrasoftObservationReader(
            plan=attempt.plan,
            plan_sha256=digest(attempt.plan),
            source=attempt.source,
            saved_points=attempt.saved,
            receipt=attempt.receipt,
            receipt_sha256=digest(attempt.receipt),
        )

    def _candidate(
        self,
        *,
        importer: QeUltrasoftFactorImporter,
        manifest: bytes,
        factors: tuple[Payload, ...],
    ) -> tuple[dict[tuple[int, int, str], bytes], list[tuple[str, str]]]:
        """No reference actions or their digests enter this calculation."""
        points = importer.execute(
            manifest=manifest, manifest_sha256=digest(manifest), payloads=factors
        )
        actions: dict[tuple[int, int, str], bytes] = {}
        sites = []
        for point in points:
            basis = point.overlap.sites[0].basis
            for site in point.overlap.sites:
                sites.append(
                    (
                        digest(
                            site.projectors.magnitude.astype("<c16").tobytes(order="F")
                        ),
                        digest(
                            site.augmentation.magnitude.real.astype("<f8").tobytes(
                                order="F"
                            )
                        ),
                    )
                )
            for block, x in enumerate(probes_for_rows(n=len(basis.miller_indices)), 1):
                probes = (
                    point.saved_bands
                    if block == 1
                    else ComplexMatrixQuantity(magnitude=x, unit=Unitless())
                )
                response = point.overlap.execute(basis=basis, probes=probes)
                for role, matrix in (
                    ("input", probes),
                    ("full", response.full),
                    ("correction", response.correction),
                ):
                    actions[basis.point_index, block, role] = matrix.magnitude.astype(
                        "<c16"
                    ).tobytes(order="F")
        return actions, sites

    def test__QeUltrasoftObservationReader__execute__imported_candidate(
        self, *, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Compute both points first, then transport C against analytic A and B."""
        seed = synthetic_attempt()
        importer = QeUltrasoftFactorImporter(
            plan=seed.plan,
            plan_sha256=digest(seed.plan),
            source=seed.source,
            saved_points=seed.saved,
        )
        actions, sites = self._candidate(
            importer=importer, manifest=seed.manifests[0], factors=seed.streams[0]
        )
        assert len(actions) == 45
        monkeypatch.delattr(QeUltrasoftOverlap, "execute")

        def sealed(part: str, ik: int, block: int, role: str, data: bytes) -> bytes:
            return actions[ik, block, role] if part == "C-actions" else data

        attempt = synthetic_attempt(change=sealed)
        assert attempt.plan == seed.plan and attempt.manifests[0] == seed.manifests[0]
        assert sites == [
            (s["projectors"], s["augmentation"])
            for s in json.loads(attempt.seal)["sites"]
        ]
        result = self._reader(attempt=attempt).execute(
            seal=attempt.seal, manifests=attempt.manifests, streams=attempt.streams
        )
        assert result.outcome == "pass"

    def test__QeUltrasoftObservationReader__execute__analytical_responses(
        self, *, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        attempt = synthetic_attempt()
        assert sum(map(len, attempt.streams)) == 180
        assert (
            sum(len(data) for stream in attempt.streams for _, data in stream) == 636304
        )
        monkeypatch.delattr(QeUltrasoftFactorImporter, "execute")
        monkeypatch.delattr(QeUltrasoftOverlap, "execute")
        result = self._reader(attempt=attempt).execute(
            seal=attempt.seal,
            manifests=attempt.manifests,
            streams=tuple(iter(s) for s in attempt.streams),
        )
        assert result.plan_sha256 == digest(attempt.plan)
        assert result.receipt_sha256 == digest(attempt.receipt)
        assert result.seal_sha256 == digest(attempt.seal)
        assert result.manifest_sha256 == tuple(map(digest, attempt.manifests))
        assert result.outcome == "pass"
        for point, ik, count in zip(result.points, (7, 3), (1003, 1123), strict=True):
            assert point.point_index == ik and point.source_id == result.plan_sha256
            assert len(point.checks) == count
            assert all(check.outcome == "pass" for check in point.checks)
            signals = [
                check for check in point.checks if check.subject == "direct signal"
            ]
            assert len(signals) == 2
            assert signals[0].squared_value == 2 and signals[1].squared_value == 8

    @pytest.mark.parametrize(
        ("path", "name"),
        [("C-actions", "candidate"), ("B-actions", "reference")],
        ids=["sealed-candidate", "instrumented-reference"],
    )
    def test__QeUltrasoftObservationReader__execute__transported_omission(
        self, *, path: str, name: str
    ) -> None:
        def omit(part: str, ik: int, block: int, role: str, data: bytes) -> bytes:
            return (
                bytes(len(data))
                if (part, ik, block, role) == (path, 3, 3, "correction")
                else data
            )

        attempt = synthetic_attempt(change=omit)
        result = self._reader(attempt=attempt).execute(
            seal=attempt.seal, manifests=attempt.manifests, streams=attempt.streams
        )
        first, second = result.points
        assert first.outcome == "pass" and second.outcome == result.outcome == "fail"
        failures = {
            c.column: c.squared_value
            for c in second.checks
            if c.block == 3
            and c.subject == name + " correction relative"
            and c.outcome == "fail"
        }
        assert failures.keys() == {1, 2, None}
        assert failures[1] == 2 and failures[2] == 8 and failures[None] == 10

    @pytest.mark.parametrize(
        "fault",
        [
            pytest.param("sites", id="exchange-complete-sites"),
            pytest.param("augmentation", id="exchange-augmentation-only"),
            pytest.param("phase", id="unit-phase-on-one-projector"),
        ],
    )
    def test__QeUltrasoftObservationReader__execute__sealed_site_identity(
        self, *, fault: str
    ) -> None:
        """Reject matching A/B substitutions against independent saved-site hashes.

        Swapping whole sites or rephasing a column with diagonal augmentation
        leaves the analytic action unchanged. Agreement of responses cannot
        replace the identity check. These are invented bytes, not native data.

        Parameters
        ----------
        fault
            Substitution in both reference inventories at the 33-row point.
        """
        seed: SyntheticAttempt = synthetic_attempt()
        factors: dict[str, bytes] = {
            role: data for (_, _, ik, _, role), data in seed.streams[0] if ik == 3
        }
        assert factors["qq-1"] != factors["qq-2"]

        def change(part: str, ik: int, block: int, role: str, data: bytes) -> bytes:
            """Alter both factor streams before binding, never the action streams."""
            if ik != 3 or part not in ("A-factors", "B-factors"):
                return data
            if fault in ("sites", "augmentation") and role in ("qq-1", "qq-2"):
                return factors["qq-2" if role == "qq-1" else "qq-1"]
            if role == "vkb" and fault == "sites":
                # Each species occupies 18 contiguous columns of complex128.
                split: int = 18 * 33 * 16
                return data[split:] + data[:split]
            if role == "vkb" and fault == "phase":
                # The first packed column is atom two's e_13. Rotate 1 to i.
                offset: int = 12 * 16
                assert data[offset : offset + 16] == pack("<dd", 1, 0)
                return data[:offset] + pack("<dd", 0, 1) + data[offset + 16 :]
            return data

        attempt: SyntheticAttempt = synthetic_attempt(change=change)
        assert attempt.plan == seed.plan and attempt.streams[2:] == seed.streams[2:]
        assert json.loads(attempt.seal)["sites"] == json.loads(seed.seal)["sites"]
        for index in (0, 1):
            assert attempt.manifests[index] != seed.manifests[index]
        assert all(a == b for (_, a), (_, b) in zip(*attempt.streams[:2], strict=True))
        reader: QeUltrasoftObservationReader = self._reader(attempt=attempt)
        with pytest.raises(ValueError, match="^observation length or digest differs$"):
            reader.execute(
                seal=attempt.seal, manifests=attempt.manifests, streams=attempt.streams
            )

    @pytest.mark.parametrize(
        ("fault", "message"),
        [
            ("flipped-input", "probe bytes"),
            ("reference-full", "changed full"),
            ("nonfinite", "invalid complex"),
            ("repeat", "repeated coordinate"),
            ("one-factor", "factor bytes"),
            ("both-factors", "digest"),
            ("bad-global", "global rank"),
            pytest.param(
                "equal-rows",
                "reference global rank disagrees with saved labels",
                id="exchange-equal-saved-rows",
            ),
            pytest.param(
                "duplicate-rank", "invalid global indices", id="duplicate-global-rank"
            ),
            ("wrong-offset", "offset"),
            ("axis", "channel"),
            ("local-trace", "digest"),
        ],
    )
    def test__QeUltrasoftObservationReader__execute__reject_semantic_fault(
        self, *, fault: str, message: str
    ) -> None:
        """Require a binding failure after rebuilding the synthetic inventories.

        Parameters
        ----------
        fault
            Association or response defect injected at the nonzero point.
        message
            Diagnostic distinguishing the expected check from a later failure.
        """

        def changed(part: str, ik: int, block: int, role: str, data: bytes) -> bytes:
            if ik != 3:
                return data
            if (
                fault == "flipped-input"
                and block == 3
                and role == "input"
                and part != "C-actions"
            ):
                # First native row is saved row four: flip the real zero in A and B.
                return pack("<d", -0.0) + data[8:]
            if (fault, part, block, role) == ("reference-full", "B-actions", 8, "full"):
                return bytes(len(data))
            if (fault, part, block, role) == ("nonfinite", "C-actions", 8, "full"):
                return pack("<d", float("nan")) + data[8:]
            if (fault, part, block, role) == ("repeat", "C-actions", 4, "correction"):
                return bytes(len(data))
            if role == "vkb" and (
                fault == "both-factors"
                or (fault == "one-factor" and part == "B-factors")
            ):
                return pack("<d", -0.0) + data[8:]
            if fault == "bad-global" and role == "global":
                return data[8:16] + data[:8] + data[16:]
            if fault == "equal-rows" and role == "global":
                # Exchange ranks for e_1 and e_2, both absent from all 20 bands.
                return pack("<4q", 40, 20, 10, 30) + data[32:]
            if fault == "duplicate-rank" and role == "global":
                return pack("<4q", 40, 10, 10, 30) + data[32:]
            if fault == "wrong-offset" and role == "atoms":
                return pack("<6q", 2, 18, 0, 1, 18, 18)
            if fault == "axis" and role == "qq-column" and part == "B-factors":
                return data[24:48] + data[:24] + data[48:]
            if fault == "local-trace" and role == "igk" and part == "B-factors":
                return pack("<q", 900) + data[8:]
            return data

        attempt = synthetic_attempt(change=changed)
        with pytest.raises(ValueError, match=message):
            self._reader(attempt=attempt).execute(
                seal=attempt.seal, manifests=attempt.manifests, streams=attempt.streams
            )
