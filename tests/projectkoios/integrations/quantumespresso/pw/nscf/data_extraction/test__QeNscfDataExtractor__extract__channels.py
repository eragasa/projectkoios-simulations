"""Check NSCF shape declarations against native channel widths."""

from __future__ import annotations

import pytest

from projectkoios.integrations.quantumespresso.pw.nscf.data_extraction import (
    QeNscfData,
    QeNscfDataExtractor,
)
from projectkoios.integrations.quantumespresso.qexsd.parsing import (
    QuantumEspressoXsdDocumentParser,
)
from projectkoios.integrations.quantumespresso.qexsd.records import QexsdDocument
from tests.projectkoios.integrations.quantumespresso.resources.spectral import (
    LSDA,
    spectral_source,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]

_STDOUT: bytes = b"Program PWSCF v.7.5\nnumber of k points= 2\nJOB DONE.\n"


class TestQeNscfDataExtractor:
    """Correlate one input band count with both output blocks."""

    def test__QeNscfDataExtractor__extract__native_channels(self) -> None:
        """Retain both channel blocks and the shared spatial weights."""
        doc: QexsdDocument = QuantumEspressoXsdDocumentParser(
            source=spectral_source()
        ).execute()
        data: QeNscfData = QeNscfDataExtractor(
            expected_band_count=3,
            expected_kpoint_count=2,
            stdout_relative_path="pw.out",
            stderr_relative_path="pw.err",
        ).extract(stdout_payload=_STDOUT, stderr_payload=b"", qexsd_document=doc)
        assert data.consistency.declared_band_count_matches
        assert data.band_count == 6 and data.sampled_k_point_count == 2
        assert data.band_layout == data.spectral.band_layout == doc.band_layout
        assert data.band_layout.uniform_band_count == 3
        assert data.k_point_weights == (0.25, 0.75)
        assert data.eigenvalues[1] == (-3, 4, 6, -2, 0, 9)
        assert data.occupations == ((1, 1, 0, 1, 0, 0), (1, 0, 0, 1, 1, 0))

    @pytest.mark.adversarial
    @pytest.mark.parametrize(
        ("fields", "expected"),
        [
            pytest.param(LSDA, 6, id="row-width-is-not-nbnd"),
            pytest.param(
                LSDA.replace(b">3<", b">2<", 1).replace(b">3<", b">4<"),
                3,
                id="equal-total-unequal-blocks",
            ),
        ],
    )
    def test__QeNscfDataExtractor__extract__incompatible_widths(
        self, *, fields: bytes, expected: int
    ) -> None:
        """Require the configured width in each channel.

        Parameters
        ----------
        fields, expected
            Output dimensions and incompatible input nbnd.
        """
        doc: QexsdDocument = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=fields)
        ).execute()
        extractor: QeNscfDataExtractor = QeNscfDataExtractor(
            expected_band_count=expected,
            expected_kpoint_count=2,
            stdout_relative_path="pw.out",
            stderr_relative_path="pw.err",
        )
        with pytest.raises(ValueError, match="band count disagrees"):
            extractor.extract(
                stdout_payload=_STDOUT, stderr_payload=b"", qexsd_document=doc
            )
