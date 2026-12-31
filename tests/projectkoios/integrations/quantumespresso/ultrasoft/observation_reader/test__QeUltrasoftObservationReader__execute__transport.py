"""Reject incomplete attempts, including valid numerical prefixes and late errors."""

import json
from collections.abc import Iterator
from dataclasses import replace

import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.observation_reader import (
    QeUltrasoftObservationReader,
)

from ..resources.observations import (
    PARTS,
    Payload,
    SyntheticAttempt,
    digest,
    synthetic_attempt,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftObservationReader:
    def _reader(self, *, attempt: SyntheticAttempt) -> QeUltrasoftObservationReader:
        return QeUltrasoftObservationReader(
            plan=attempt.plan,
            plan_sha256=digest(attempt.plan),
            source=attempt.source,
            saved_points=attempt.saved,
            receipt=attempt.receipt,
            receipt_sha256=digest(attempt.receipt),
        )

    @pytest.mark.parametrize(
        "fault",
        [
            "parent",
            "producer",
            "attempt",
            "part",
            "role",
            "count",
            "order",
            "missing",
            "extra",
            "boolean",
            "uppercase",
        ],
    )
    def test__QeUltrasoftObservationReader__execute__validate_before_iteration(
        self, *, fault: str
    ) -> None:
        attempt = synthetic_attempt()
        # Last manifest: update its external binding, not the producer's parent.
        rec = json.loads(attempt.manifests[-1])
        entries = rec["entries"]
        if fault == "parent":
            rec["parents"] = [digest(attempt.manifests[0])]
        elif fault in ("producer", "attempt", "part"):
            rec[fault] = "0" * 64
        elif fault == "role":
            entries[-1]["role"] = "full"
        elif fault == "count":
            entries[-1]["byte_count"] += 16
        elif fault == "order":
            entries[-2:] = entries[-2:][::-1]
        elif fault == "missing":
            entries.pop()
        elif fault == "extra":
            entries.append(entries[-1])
        elif fault == "boolean":
            entries[0]["block"] = True
        else:
            entries[-1]["sha256"] = "A" * 64
        raw = json.dumps(rec).encode()
        receipt = attempt.receipt.replace(
            digest(attempt.manifests[-1]).encode(), digest(raw).encode()
        )
        reader = self._reader(attempt=replace(attempt, receipt=receipt))

        def unread() -> Iterator[Payload]:
            raise AssertionError("payload accessed before manifest validation")
            yield from ()

        with pytest.raises(
            ValueError, match="association|layout|inventory|scalar|lowercase"
        ):
            reader.execute(
                seal=attempt.seal,
                manifests=(*attempt.manifests[:-1], raw),
                streams=tuple(unread() for _ in PARTS),
            )

    @pytest.mark.parametrize(
        "fault",
        ["truncated", "padding", "stale", "missing", "duplicate", "key", "bool-key"],
    )
    def test__QeUltrasoftObservationReader__execute__entry_identity(
        self, *, fault: str
    ) -> None:
        attempt = synthetic_attempt()
        stream = list(attempt.streams[0])
        key, raw = stream[15]
        if fault == "missing":
            stream.pop()
        elif fault == "duplicate":
            stream.append(stream[-1])
        elif fault in ("key", "bool-key"):
            stream[15] = ((*key[:3], False if fault == "bool-key" else 1, key[-1]), raw)
        else:
            changed = {
                "truncated": raw[:-1],
                "padding": raw + b"\x00",
                "stale": bytes(len(raw)),
            }
            stream[15] = key, changed[fault]
        with pytest.raises(ValueError, match="digest|incomplete|extra|payload key"):
            self._reader(attempt=attempt).execute(
                seal=attempt.seal,
                manifests=attempt.manifests,
                streams=(stream, *attempt.streams[1:]),
            )

    @pytest.mark.parametrize(
        "extra",
        [False, True],
        ids=["missing-last-correction", "added-original-correction"],
    )
    def test__QeUltrasoftObservationReader__execute__final_action_inventory(
        self, *, extra: bool
    ) -> None:
        attempt = synthetic_attempt()
        *prefix, a, b = attempt.streams
        key, data = b[-1]
        assert key[2:] == (3, 8, "correction")
        if extra:
            a = (*a, ((key[0], "A-actions", 3, 8, "correction"), data))
        else:
            b = b[:-1]
        with pytest.raises(ValueError, match="extra" if extra else "incomplete"):
            self._reader(attempt=attempt).execute(
                seal=attempt.seal, manifests=attempt.manifests, streams=(*prefix, a, b)
            )

    def test__QeUltrasoftObservationReader__execute__independent_cursors(self) -> None:
        """Interleaved factor keys would otherwise pass both end checks."""
        attempt = synthetic_attempt()
        a, b, *actions = attempt.streams
        shared = iter((*a[:15], *b[:15], *a[15:], *b[15:]))
        with pytest.raises(ValueError, match="aliased observation streams"):
            self._reader(attempt=attempt).execute(
                seal=attempt.seal,
                manifests=attempt.manifests,
                streams=(shared, shared, *actions),
            )

    @pytest.mark.parametrize("index", range(5), ids=PARTS)
    def test__QeUltrasoftObservationReader__execute__require_complete_trailers(
        self, *, index: int
    ) -> None:
        attempt = synthetic_attempt()

        def interrupted() -> Iterator[Payload]:
            yield from attempt.streams[index]
            raise OSError("failed external close")

        with pytest.raises(OSError, match="external close"):
            self._reader(attempt=attempt).execute(
                seal=attempt.seal,
                manifests=attempt.manifests,
                streams=(
                    *attempt.streams[:index],
                    interrupted(),
                    *attempt.streams[index + 1 :],
                ),
            )

    @pytest.mark.parametrize(
        "field",
        [
            "a_factors",
            "c_actions",
            "candidate",
            "atom",
            "projectors",
            "augmentation",
            "missing-site",
        ],
    )
    def test__QeUltrasoftObservationReader__execute__bind_all_sites(
        self, *, field: str
    ) -> None:
        attempt = synthetic_attempt()
        seal = json.loads(attempt.seal)
        if field == "missing-site":
            seal["sites"].pop()
        elif field == "atom":
            seal["sites"][-1]["atom"] = 1
        elif field in ("augmentation", "projectors"):
            seal["sites"][-1][field] = seal["sites"][-2][field]
        else:
            seal[field] = "0" * 64
        raw = json.dumps(seal).encode()
        receipt = attempt.receipt.replace(
            digest(attempt.seal).encode(), digest(raw).encode()
        )
        with pytest.raises(ValueError, match="seal|site order|digest|inventory"):
            self._reader(attempt=replace(attempt, receipt=receipt)).execute(
                seal=raw, manifests=attempt.manifests, streams=attempt.streams
            )
