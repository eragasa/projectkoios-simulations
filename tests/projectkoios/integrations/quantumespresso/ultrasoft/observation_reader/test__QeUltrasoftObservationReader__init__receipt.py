"""Exercise the synthetic external binding, not real process chronology."""

import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.observation_reader import (
    QeUltrasoftObservationReader,
)

from ..resources.observations import digest, synthetic_attempt

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftObservationReader:
    @pytest.mark.parametrize(
        "release", [b"30", b"31", b'"32"'], ids=["early", "simultaneous", "string"]
    )
    def test__QeUltrasoftObservationReader__init__release_order(
        self, *, release: bytes
    ) -> None:
        attempt = synthetic_attempt()
        raw = attempt.receipt.replace(b'"released":32', b'"released":' + release)
        with pytest.raises(ValueError, match="release must follow"):
            QeUltrasoftObservationReader(
                plan=attempt.plan,
                plan_sha256=digest(attempt.plan),
                source=attempt.source,
                saved_points=attempt.saved,
                receipt=raw,
                receipt_sha256=digest(raw),
            )

    @pytest.mark.parametrize(
        "rebind", [False, True], ids=["external-digest", "different-plan"]
    )
    def test__QeUltrasoftObservationReader__init__independent_identity(
        self, *, rebind: bool
    ) -> None:
        attempt = synthetic_attempt()
        raw = attempt.receipt.replace(digest(attempt.plan).encode(), b"0" * 64)
        with pytest.raises(
            ValueError, match="receipt association" if rebind else "length or digest"
        ):
            QeUltrasoftObservationReader(
                plan=attempt.plan,
                plan_sha256=digest(attempt.plan),
                source=attempt.source,
                saved_points=attempt.saved,
                receipt=raw,
                receipt_sha256=digest(raw if rebind else attempt.receipt),
            )
