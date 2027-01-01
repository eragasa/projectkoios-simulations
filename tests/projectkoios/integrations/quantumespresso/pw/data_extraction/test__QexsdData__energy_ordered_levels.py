"""Verify spatial energy ordering without assigning a physical filling."""

import pytest

from projectkoios.integrations.quantumespresso.pw.data_extraction.qexsd import QexsdData
from projectkoios.integrations.quantumespresso.qexsd.parsing import (
    QuantumEspressoXsdDocumentParser,
)
from projectkoios.integrations.quantumespresso.qexsd.spectral import QexsdBandChannel
from tests.projectkoios.integrations.quantumespresso.resources.qexsd_fixtures import (
    QEXSD_FIXTURES,
)
from tests.projectkoios.integrations.quantumespresso.resources.spectral import (
    LSDA,
    ROWS,
    spectral_source,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQexsdData:
    """Use hand-labelled native slots as the ordering oracle."""

    def test__QexsdData__energy_ordered_levels__crossings(self) -> None:
        """Carry occupations and indices through opposite channel populations."""
        doc = QuantumEspressoXsdDocumentParser(source=spectral_source()).execute()
        data = QexsdData.from_document(document=doc)
        first = data.energy_ordered_levels(k_point_index=1)
        second = data.energy_ordered_levels(k_point_index=2)
        up, down = QexsdBandChannel.up, QexsdBandChannel.down
        assert tuple(
            (x.k_point_index, x.channel, x.band_index, x.eigenvalue, x.occupation)
            for x in first + second
        ) == (
            (1, up, 1, -5, 1),
            (1, down, 1, -4, 1),
            (1, up, 2, 1, 1),
            (1, down, 2, 3, 0),
            (1, down, 3, 7, 0),
            (1, up, 3, 8, 0),
            (2, up, 1, -3, 1),
            (2, down, 1, -2, 1),
            (2, down, 2, 0, 1),
            (2, up, 2, 4, 0),
            (2, up, 3, 6, 0),
            (2, down, 3, 9, 0),
        )
        assert doc.eigenvalues == ((-5, 1, 8, -4, 3, 7), (-3, 4, 6, -2, 0, 9))
        # Raw slots 3/4 give -4 - 8 = -12; common ranks give 3 - 1 = +2.
        assert (
            min(first[3].eigenvalue, second[3].eigenvalue)
            - max(first[2].eigenvalue, second[2].eigenvalue)
            == 2
        )

    def test__QexsdData__energy_ordered_levels__asymmetric_tie(self) -> None:
        """Split 2+4 rather than 3+3; keep XML order at a cross-channel tie."""
        rows = ROWS.replace(b"-5 1 8 -4 3 7", b"-5 1 -4 1 3 7").replace(
            b"-3 4 6 -2 0 9", b"-3 4 -2 0 6 9"
        )
        rows = rows.replace(b"<occupations size='6'>1 1 0 1 0 0</occupations>", b"")
        rows = rows.replace(b"<occupations size='6'>1 0 0 1 1 0</occupations>", b"")
        fields = LSDA.replace(b">3<", b">2<", 1).replace(b">3<", b">4<")
        doc = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=fields, rows=rows)
        ).execute()
        levels = QexsdData.from_document(document=doc).energy_ordered_levels(
            k_point_index=1
        )
        assert tuple(x.band_index for x in levels) == (1, 1, 2, 2, 3, 4)
        assert tuple(x.channel.value for x in levels) == (
            "up",
            "down",
            "up",
            "down",
            "down",
            "down",
        )
        assert all(x.occupation is None for x in levels)
        assert doc.band_layout.uniform_band_count is None

    @pytest.mark.adversarial
    @pytest.mark.parametrize(
        ("bad_row", "channel"),
        [
            pytest.param(b"-3 6 4 -2 0 9", "up", id="up"),
            pytest.param(b"-3 4 6 -2 9 0", "down", id="down"),
        ],
    )
    def test__QexsdData__energy_ordered_levels__unordered_block(
        self, *, bad_row: bytes, channel: str
    ) -> None:
        """Do not hide an internal inversion by globally sorting the row.

        Parameters
        ----------
        bad_row, channel
            Second spatial row and the channel with reversed native energies.
        """
        doc = QuantumEspressoXsdDocumentParser(
            source=spectral_source(rows=ROWS.replace(b"-3 4 6 -2 0 9", bad_row))
        ).execute()
        data = QexsdData.from_document(document=doc)
        with pytest.raises(ValueError, match=f"unordered {channel} eigenvalue block"):
            data.energy_ordered_levels(k_point_index=2)

    @pytest.mark.parametrize(
        ("noncolin", "channel"),
        [
            pytest.param(b"false", QexsdBandChannel.scalar, id="paired"),
            pytest.param(b"true", QexsdBandChannel.spinor, id="nonmagnetic-spinor"),
        ],
    )
    def test__QexsdData__energy_ordered_levels__single_block(
        self, *, noncolin: bytes, channel: QexsdBandChannel
    ) -> None:
        """Preserve native multiplicity and order even without magnetization.

        Parameters
        ----------
        noncolin, channel
            Native output flag and expected single-block identity.
        """
        fields = (
            b"<lsda>false</lsda><noncolin>" + noncolin + b"</noncolin><nbnd>6</nbnd>"
        )
        rows = ROWS.replace(b"-5 1 8 -4 3 7", b"-5 -4 1 3 7 8").replace(
            b"-3 4 6 -2 0 9", b"-3 -2 0 4 6 9"
        )
        doc = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=fields, rows=rows)
        ).execute()
        data = QexsdData.from_document(document=doc)
        levels = data.energy_ordered_levels(k_point_index=2)
        assert tuple(x.band_index for x in levels) == (1, 2, 3, 4, 5, 6)
        assert tuple(x.eigenvalue for x in levels) == (-3, -2, 0, 4, 6, 9)
        assert all(x.channel is channel for x in levels)

    @pytest.mark.adversarial
    @pytest.mark.parametrize(
        "index", [0, -1, 3, True], ids=["zero", "negative", "past-end", "bool"]
    )
    def test__QexsdData__energy_ordered_levels__index(self, *, index: int) -> None:
        """Reject aliases and indices outside the two spatial rows.

        Parameters
        ----------
        index
            Invalid one-based index, including a Boolean lookalike.
        """
        doc = QuantumEspressoXsdDocumentParser(source=spectral_source()).execute()
        data = QexsdData.from_document(document=doc)
        with pytest.raises(ValueError, match="one-based spatial index"):
            data.energy_ordered_levels(k_point_index=index)

    def test__QexsdData__energy_ordered_levels__legacy(self) -> None:
        """Preserve unflagged rows but never infer pairing from their width."""
        doc = QEXSD_FIXTURES.controlled_document()
        assert doc.band_layout.blocks == ((QexsdBandChannel.unspecified, 2),)
        data = QexsdData.from_document(document=doc)
        with pytest.raises(ValueError, match="explicit QEXSD spin flags"):
            data.energy_ordered_levels(k_point_index=1)
