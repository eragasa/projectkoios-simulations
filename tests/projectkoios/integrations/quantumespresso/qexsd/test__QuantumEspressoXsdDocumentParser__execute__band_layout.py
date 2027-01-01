"""Verify native output declarations independently of the input band request."""

from __future__ import annotations

import pytest

from projectkoios.integrations.quantumespresso.qexsd.parsing import (
    QuantumEspressoXsdDocumentParser,
)
from projectkoios.integrations.quantumespresso.qexsd.spectral import QexsdBandChannel

from ..resources.spectral import LSDA, ROWS, SPINOR, spectral_source

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQuantumEspressoXsdDocumentParser:
    """Check synthetic declarations, all spatial rows, and raw values."""

    def test__QuantumEspressoXsdDocumentParser__execute__collinear(self) -> None:
        """Keep both blocks and the shared spatial weights in source order."""
        doc = QuantumEspressoXsdDocumentParser(source=spectral_source()).execute()
        layout = doc.band_layout
        assert layout.lsda is True and layout.noncolin is False
        assert layout.spinorbit is False and layout.nbnd is None
        assert (layout.nbnd_up, layout.nbnd_dw) == (3, 3)
        assert layout.blocks == ((QexsdBandChannel.up, 3), (QexsdBandChannel.down, 3))
        assert (doc.band_count, doc.sampled_k_point_count) == (6, 2)
        assert doc.k_points == ((0.0, 0.0, 0.0), (0.5, 0.0, 0.0))
        assert doc.k_point_weights == (0.25, 0.75)
        assert doc.eigenvalues == ((-5, 1, 8, -4, 3, 7), (-3, 4, 6, -2, 0, 9))
        assert doc.occupations == ((1, 1, 0, 1, 0, 0), (1, 0, 0, 1, 1, 0))

    def test__QuantumEspressoXsdDocumentParser__execute__xml_space(self) -> None:
        """Allow all four XML whitespace characters around flags and counts."""
        fields: bytes = LSDA.replace(b"true", b"\t true&#xD;\n").replace(
            b">3<", b">\n&#xD;+3 \t<"
        )
        parser: QuantumEspressoXsdDocumentParser = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=fields)
        )
        layout = parser.execute().band_layout
        assert layout.lsda is True
        assert (layout.nbnd_up, layout.nbnd_dw) == (3, 3)

    @pytest.mark.parametrize(
        ("declarations", "channel", "weights"),
        [
            pytest.param(
                b"<lsda>0</lsda><noncolin>0</noncolin><nbnd>6</nbnd>",
                QexsdBandChannel.scalar,
                (0.5, 1.5),
                id="paired-scalar",
            ),
            pytest.param(SPINOR, QexsdBandChannel.spinor, (0.25, 0.75), id="spinor"),
            pytest.param(
                SPINOR + b"<spinorbit>1</spinorbit>",
                QexsdBandChannel.spinor,
                (0.25, 0.75),
                id="spin-orbit",
            ),
        ],
    )
    def test__QuantumEspressoXsdDocumentParser__execute__single_block(
        self,
        *,
        declarations: bytes,
        channel: QexsdBandChannel,
        weights: tuple[float, float],
    ) -> None:
        """Distinguish equal widths without normalizing or expanding.

        Parameters
        ----------
        declarations, channel, weights
            Output metadata, expected label and independently chosen raw weights.
        """
        rows = ROWS.replace(b"-5 1 8 -4 3 7", b"-5 -4 1 3 7 8").replace(
            b"-3 4 6 -2 0 9", b"-3 -2 0 4 6 9"
        )
        if channel is QexsdBandChannel.scalar:
            rows = rows.replace(b"0.25", b"0.5").replace(b"0.75", b"1.5")
        doc = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=declarations, rows=rows)
        ).execute()
        assert doc.band_layout.blocks == ((channel, 6),)
        assert doc.band_layout.nbnd == 6
        assert doc.band_layout.nbnd_up is doc.band_layout.nbnd_dw is None
        assert doc.k_point_weights == weights
        assert doc.eigenvalues[1] == (-3, -2, 0, 4, 6, 9)

    @pytest.mark.adversarial
    @pytest.mark.parametrize(
        ("fields", "fault"),
        [
            pytest.param(
                LSDA.replace(b"<nbnd_dw>3</nbnd_dw>", b""), "LSDA", id="up-only"
            ),
            pytest.param(
                LSDA.replace(b"<nbnd_up>3</nbnd_up>", b""), "LSDA", id="down-only"
            ),
            pytest.param(LSDA + b"<nbnd>6</nbnd>", "LSDA", id="mixed"),
            pytest.param(LSDA.replace(b">3<", b">0<", 1), "positive", id="zero"),
            pytest.param(
                LSDA.replace(b">3<", b">0_3<", 1), "positive", id="not-xml-integer"
            ),
            pytest.param(
                LSDA.replace(b"true", b"true<extra/>false"),
                "single text token",
                id="nested-flag",
            ),
            pytest.param(
                b"<nbnd_up>3</nbnd_up><nbnd_dw>3</nbnd_dw>",
                "single-block",
                id="unflagged-pair",
            ),
            pytest.param(
                LSDA.replace(b">3<", b">2<", 1), "band counts", id="wrong-sum"
            ),
            pytest.param(LSDA + b"<nbnd_up>3</nbnd_up>", "duplicated", id="duplicate"),
            pytest.param(
                LSDA.replace(b"true", b"false"), "single-block", id="scalar-pair"
            ),
            pytest.param(LSDA.replace(b"false", b"true", 1), "both be true", id="both"),
            pytest.param(LSDA.replace(b"true", b"yes"), "XML boolean", id="bad-flag"),
            pytest.param(
                LSDA.replace(b"true", b"&#xA0;true"),
                "lsda must be an XML boolean",
                id="nonbreaking-space-before-flag",
            ),
            pytest.param(
                LSDA.replace(b">3<", b">3&#xA0;<", 1),
                "nbnd_up must be a positive integer",
                id="nonbreaking-space-after-count",
            ),
            pytest.param(LSDA + b"<lsda>true</lsda>", "duplicated", id="two-flags"),
            pytest.param(
                SPINOR.replace(b"<lsda>false</lsda>", b""), "both lsda", id="partial"
            ),
            pytest.param(
                SPINOR.replace(b"true", b"false") + b"<spinorbit>1</spinorbit>",
                "spinorbit requires",
                id="scalar-soc",
            ),
            pytest.param(
                SPINOR + b"<nbnd_dw>6</nbnd_dw>", "single-block", id="spinor-pair"
            ),
        ],
    )
    def test__QuantumEspressoXsdDocumentParser__execute__invalid_layout(
        self, *, fields: bytes, fault: str
    ) -> None:
        """Reject ambiguous output instead of falling back to input or width.

        Parameters
        ----------
        fields, fault
            Malformed declaration and expected failure reason.
        """
        parser = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=fields)
        )
        with pytest.raises(ValueError, match=fault):
            parser.execute()

    @pytest.mark.adversarial
    @pytest.mark.parametrize(
        ("before", "after", "fault"),
        [
            pytest.param(
                b"size='6'>-3 4 6 -2 0 9",
                b"size='5'>-3 4 6 -2 0",
                "band counts",
                id="short-energy",
            ),
            pytest.param(
                b"size='6'>1 0 0 1 1 0",
                b"size='5'>1 0 0 1 1",
                "occupation",
                id="short-occupation",
            ),
            pytest.param(
                b"<occupations size='6'>1 0 0 1 1 0</occupations>",
                b"",
                "every k-point",
                id="partial-occupation",
            ),
            pytest.param(b"size='6'>-3", b"size='3'>-3", "size", id="per-spin-size"),
        ],
    )
    def test__QuantumEspressoXsdDocumentParser__execute__invalid_second_row(
        self, *, before: bytes, after: bytes, fault: str
    ) -> None:
        """Check every spatial row and both arrays, not just the first row.

        Parameters
        ----------
        before, after, fault
            Original fragment, replacement and expected structural error.
        """
        parser = QuantumEspressoXsdDocumentParser(
            source=spectral_source(rows=ROWS.replace(before, after))
        )
        with pytest.raises(ValueError, match=fault):
            parser.execute()
