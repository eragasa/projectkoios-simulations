"""Check source slots directly, without passing through energy ranking."""

from __future__ import annotations

import pytest

from projectkoios.integrations.quantumespresso.qexsd.parsing import (
    QuantumEspressoXsdDocumentParser,
)
from projectkoios.integrations.quantumespresso.qexsd.records import QexsdDocument
from projectkoios.integrations.quantumespresso.qexsd.spectral import QexsdBandLevel
from tests.projectkoios.integrations.quantumespresso.resources.qexsd_fixtures import (
    QEXSD_FIXTURES,
)
from tests.projectkoios.integrations.quantumespresso.resources.spectral import (
    LSDA,
    spectral_source,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQexsdDocument:
    """Verify native level identity independently of any PW interpretation."""

    def test__QexsdDocument__native_levels__legacy(self) -> None:
        """Read an unflagged row without inferring scalar pairing."""
        document: QexsdDocument = QEXSD_FIXTURES.controlled_document()
        levels: tuple[QexsdBandLevel, ...] = document.native_levels(k_point_index=2)
        assert tuple(
            (x.k_point_index, x.channel.value, x.band_index, x.eigenvalue, x.occupation)
            for x in levels
        ) == ((2, "unspecified", 1, -0.5, 1.0), (2, "unspecified", 2, 0.5, 0.0))

    def test__QexsdDocument__native_levels__asymmetric(self) -> None:
        """Reset the one-based index at slot three without sorting the down block."""
        fields: bytes = LSDA.replace(b">3<", b">2<", 1).replace(b">3<", b">4<")
        document: QexsdDocument = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=fields)
        ).execute()
        levels: tuple[QexsdBandLevel, ...] = document.native_levels(k_point_index=2)
        assert tuple(
            (x.k_point_index, x.channel.value, x.band_index, x.eigenvalue, x.occupation)
            for x in levels
        ) == (
            (2, "up", 1, -3.0, 1.0),
            (2, "up", 2, 4.0, 0.0),
            (2, "down", 1, 6.0, 0.0),
            (2, "down", 2, -2.0, 1.0),
            (2, "down", 3, 0.0, 1.0),
            (2, "down", 4, 9.0, 0.0),
        )
