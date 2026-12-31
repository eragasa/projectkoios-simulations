"""Reject malformed plan bytes even when the synthetic digest matches."""

import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.factor_import import (
    QeUltrasoftFactorImporter,
)

from ..resources.observations import digest, synthetic_attempt

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftFactorImporter:
    @pytest.mark.parametrize(
        "token",
        [
            b"true",
            b"null",
            b"24.0",
            b"24e0",
            b"NaN",
            b"Infinity",
            b'"24"',
            b"-0",
            b"024",
            b"9223372036854775808",
            b"20",
            b"2049",
        ],
        ids=[
            "boolean",
            "null",
            "float",
            "exponent",
            "nan",
            "infinity",
            "string",
            "negative-zero",
            "leading-zero",
            "int64-overflow",
            "no-complement",
            "too-large",
        ],
    )
    def test__QeUltrasoftFactorImporter__init__row_count(self, *, token: bytes) -> None:
        attempt = synthetic_attempt()
        plan = attempt.plan.replace(b'"rows":24', b'"rows":' + token)
        with pytest.raises(ValueError):
            QeUltrasoftFactorImporter(
                plan=plan,
                plan_sha256=digest(plan),
                source=attempt.source,
                saved_points=attempt.saved,
            )

    @pytest.mark.parametrize(
        ("old", "new"),
        [
            (b'"ik":7', b'"ik":7,"\\u0069k":7'),
            (b'"ik":3', b'"ik":7'),
            (b'"ik":7', b'"ik":2147483648'),
            (b'"ik":7', b'"ik":0'),
            (b'"ik":3', b'"path":"x","ik":3'),
            (b'"ik":3,', b""),
            (b'"zero"', b'"nonzero"'),
            (b'"rows":24', b'"rows":[[[[[[24]]]]]]'),
            (b'{"profile"', b'\xef\xbb\xbf{"profile"'),
            (b'{"profile"', b'\xff{"profile"'),
        ],
        ids=[
            "escaped-duplicate",
            "same-point",
            "int32-overflow",
            "zero-index",
            "unknown-field",
            "absent-field",
            "wrong-kind",
            "nine-containers",
            "bom",
            "invalid-utf8",
        ],
    )
    def test__QeUltrasoftFactorImporter__init__closed_plan(
        self, *, old: bytes, new: bytes
    ) -> None:
        attempt = synthetic_attempt()
        plan = attempt.plan.replace(old, new, 1)
        assert plan != attempt.plan
        with pytest.raises(ValueError):
            QeUltrasoftFactorImporter(
                plan=plan,
                plan_sha256=digest(plan),
                source=attempt.source,
                saved_points=attempt.saved,
            )

    @pytest.mark.parametrize(
        "suffix", [b"{}", b" " * 2**20], ids=["extra-object", "oversize-whitespace"]
    )
    def test__QeUltrasoftFactorImporter__init__metadata_extent(
        self, *, suffix: bytes
    ) -> None:
        attempt = synthetic_attempt()
        data = attempt.plan + suffix
        with pytest.raises(ValueError):
            QeUltrasoftFactorImporter(
                plan=data,
                plan_sha256=digest(data),
                source=attempt.source,
                saved_points=attempt.saved,
            )

    def test__QeUltrasoftFactorImporter__init__exact_inputs(self) -> None:
        attempt = synthetic_attempt()
        for plan, source, saved in (
            (attempt.plan + b" ", attempt.source, attempt.saved),
            (attempt.plan, attempt.source + b" ", attempt.saved),
            (attempt.plan, attempt.source, (attempt.saved[1], attempt.saved[0])),
        ):
            with pytest.raises(ValueError, match="length or digest"):
                QeUltrasoftFactorImporter(
                    plan=plan,
                    plan_sha256=digest(attempt.plan),
                    source=source,
                    saved_points=saved,
                )
