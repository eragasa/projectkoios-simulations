"""Verify synthetic factor importer plan rejection, not native QE inputs."""

from __future__ import annotations

from json import JSONDecodeError

import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.factor_import import (
    QeUltrasoftFactorImporter,
)

from ..resources.observations import SyntheticAttempt, digest, synthetic_attempt

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftFactorImporter:
    """Check which input invariant stops construction before any factor read."""

    @pytest.mark.parametrize(
        ("token", "reason"),
        [
            pytest.param(b"true", "unexpected observation scalar", id="boolean"),
            pytest.param(b"null", "unexpected observation scalar", id="null"),
            pytest.param(b"24.0", "invalid observation number", id="float"),
            pytest.param(b"24e0", "invalid observation number", id="exponent"),
            pytest.param(b"NaN", "invalid observation number", id="nan"),
            pytest.param(b"Infinity", "invalid observation number", id="infinity"),
            pytest.param(b'"24"', "invalid point selection", id="string"),
            pytest.param(b"-0", "invalid observation integer", id="negative-zero"),
            pytest.param(
                b"9223372036854775808",
                "invalid observation integer",
                id="int64-overflow",
            ),
            pytest.param(b"20", "invalid point selection", id="no-complement"),
            pytest.param(b"2049", "invalid point selection", id="too-large"),
        ],
    )
    def test__QeUltrasoftFactorImporter__init__row_count(
        self, *, token: bytes, reason: str
    ) -> None:
        """Reject the row token itself, not a subsequent buffer or inventory mismatch.

        Parameters
        ----------
        token
            Substitute for the first synthetic point's 24 rows.
        reason
            Expected scalar, integer or point-selection diagnostic after rehashing.
        """
        attempt: SyntheticAttempt = synthetic_attempt()
        plan: bytes = attempt.plan.replace(b'"rows":24', b'"rows":' + token, 1)
        assert plan != attempt.plan
        with pytest.raises(ValueError, match=f"^{reason}$"):
            QeUltrasoftFactorImporter(
                plan=plan,
                plan_sha256=digest(plan),
                source=attempt.source,
                saved_points=attempt.saved,
            )

    @pytest.mark.parametrize(
        ("old", "new", "reason"),
        [
            pytest.param(
                b'"ik":7',
                b'"ik":7,"\\u0069k":7',
                "duplicate observation field",
                id="escaped-duplicate",
            ),
            pytest.param(
                b'"ik":3', b'"ik":7', "duplicate point selection", id="same-point"
            ),
            pytest.param(
                b'"ik":7',
                b'"ik":2147483648',
                "invalid point selection",
                id="int32-overflow",
            ),
            pytest.param(
                b'"ik":7', b'"ik":0', "invalid point selection", id="zero-index"
            ),
            pytest.param(
                b'"ik":3',
                b'"path":"x","ik":3',
                "unexpected observation fields",
                id="unknown-field",
            ),
            pytest.param(
                b'"ik":3,', b"", "unexpected observation fields", id="absent-field"
            ),
            pytest.param(
                b'"zero"', b'"nonzero"', "invalid point selection", id="wrong-kind"
            ),
            pytest.param(
                b'"rows":24',
                b'"rows":[[[[[[24]]]]]]',
                "observation metadata nesting",
                id="nine-containers",
            ),
        ],
    )
    def test__QeUltrasoftFactorImporter__init__closed_plan(
        self, *, old: bytes, new: bytes, reason: str
    ) -> None:
        """Reject a rehashed plan before validating the unchanged source trace.

        Parameters
        ----------
        old, new
            Original fragment and its replacement in the invented plan.
        reason
            Expected violation of the closed metadata or point-selection rules.
        """
        attempt: SyntheticAttempt = synthetic_attempt()
        plan: bytes = attempt.plan.replace(old, new, 1)
        assert plan != attempt.plan
        with pytest.raises(ValueError, match=f"^{reason}$"):
            QeUltrasoftFactorImporter(
                plan=plan,
                plan_sha256=digest(plan),
                source=attempt.source,
                saved_points=attempt.saved,
            )

    @pytest.mark.parametrize(
        ("old", "new", "error"),
        [
            pytest.param(
                b'"rows":24', b'"rows":024', JSONDecodeError, id="leading-zero"
            ),
            pytest.param(b"{", b"\xef\xbb\xbf{", JSONDecodeError, id="bom"),
            pytest.param(b"{", b"\xff{", UnicodeDecodeError, id="invalid-utf8"),
            pytest.param(b"", b"{}", JSONDecodeError, id="extra-object"),
        ],
    )
    def test__QeUltrasoftFactorImporter__init__encoding(
        self, *, old: bytes, new: bytes, error: type[ValueError]
    ) -> None:
        """Require a decoder failure, independent of interpreter diagnostic text.

        Parameters
        ----------
        old, new
            Replace the first fragment or append a suffix when ``old`` is empty.
        error
            Decoder exception, not a later semantic rejection of the plan.
        """
        attempt: SyntheticAttempt = synthetic_attempt()
        plan: bytes = attempt.plan.replace(old, new, 1) if old else attempt.plan + new
        assert plan != attempt.plan
        with pytest.raises(error):
            QeUltrasoftFactorImporter(
                plan=plan,
                plan_sha256=digest(plan),
                source=attempt.source,
                saved_points=attempt.saved,
            )

    def test__QeUltrasoftFactorImporter__init__metadata_extent(self) -> None:
        """Require the 1 MiB limit even for otherwise valid trailing whitespace."""
        attempt: SyntheticAttempt = synthetic_attempt()
        data: bytes = attempt.plan + b" " * 2**20
        with pytest.raises(ValueError, match="at most 1 MiB"):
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
