"""Software checks on QeUltrasoftResponse shapes without native data."""

from __future__ import annotations

from dataclasses import replace

import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.overlap import (
    QeUltrasoftResponse,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftResponse:
    """Check independent reference construction, not generated responses alone."""

    def test__QeUltrasoftResponse__init__missing_column(
        self, *, reference: QeUltrasoftResponse
    ) -> None:
        """A single correction column cannot be broadcast across two probes.

        Parameters
        ----------
        reference
            Two analytical columns from which one correction is omitted.
        """
        partial = replace(
            reference.correction, magnitude=reference.correction.magnitude[:, :1]
        )
        with pytest.raises(ValueError, match="column counts differ"):
            replace(reference, correction=partial)
