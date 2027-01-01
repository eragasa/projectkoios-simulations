"""Verify NSCF reconstruction independently of the extractor's width check."""

from __future__ import annotations

from dataclasses import replace

import pytest

from projectkoios.integrations.quantumespresso.pw.data_extraction.base import (
    QePwCapturedStreamDataExtractor,
    QePwDataSources,
)
from projectkoios.integrations.quantumespresso.pw.data_extraction.qexsd import QexsdData
from projectkoios.integrations.quantumespresso.pw.nscf.data_extraction import (
    QeNscfConsistency,
    QeNscfData,
    QeNscfSpectralData,
)
from projectkoios.integrations.quantumespresso.qexsd.parsing import (
    QuantumEspressoXsdDocumentParser,
)
from projectkoios.integrations.quantumespresso.qexsd.records import QexsdDocument
from projectkoios.integrations.quantumespresso.qexsd.spectral import QexsdBandLayout
from tests.projectkoios.integrations.quantumespresso.resources.spectral import (
    LSDA,
    spectral_source,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


_STDOUT: bytes = b"Program PWSCF v.7.5\nnumber of k points= 2\nJOB DONE.\n"
_AGREEMENT: QeNscfConsistency = QeNscfConsistency(
    terminal_status_matches=True,
    stdout_kpoint_count_matches=True,
    declared_band_count_matches=True,
    declared_kpoint_count_matches=True,
)


class TestQeNscfData:
    """Keep declared width agreement distinct from native row agreement."""

    def _sources(self, *, document: QexsdDocument) -> QePwDataSources:
        """Pair the supplied document with matching synthetic terminal output.

        Parameters
        ----------
        document
            Two-point spectrum whose layout is under test.

        Returns
        -------
        QePwDataSources
            Correlated QEXSD and streams without an execution record.
        """
        return QePwDataSources(
            streams=QePwCapturedStreamDataExtractor(
                stdout_relative_path="pw.out", stderr_relative_path="pw.err"
            ).extract(stdout_payload=_STDOUT, stderr_payload=b""),
            qexsd=QexsdData.from_document(document=document),
        )

    @pytest.mark.adversarial
    def test__QeNscfData__init__nonuniform_width(self) -> None:
        """No single input nbnd can describe a matching 2+4 output row."""
        fields: bytes = LSDA.replace(b">3<", b">2<", 1).replace(b">3<", b">4<")
        document: QexsdDocument = QuantumEspressoXsdDocumentParser(
            source=spectral_source(declarations=fields)
        ).execute()
        spectral: QeNscfSpectralData = QeNscfSpectralData.from_document(document)
        assert spectral.band_count == 6
        assert (spectral.band_layout.nbnd_up, spectral.band_layout.nbnd_dw) == (2, 4)
        sources: QePwDataSources = self._sources(document=document)
        with pytest.raises(
            ValueError, match="NSCF declaration requires equal channel widths"
        ):
            QeNscfData(sources=sources, spectral=spectral, consistency=_AGREEMENT)

    @pytest.mark.adversarial
    def test__QeNscfData__init__substituted_layout(self) -> None:
        """A six-level spinor cannot replace two three-level LSDA blocks."""
        document: QexsdDocument = QuantumEspressoXsdDocumentParser(
            source=spectral_source()
        ).execute()
        data: QeNscfData = QeNscfData(
            sources=self._sources(document=document),
            spectral=QeNscfSpectralData.from_document(document),
            consistency=_AGREEMENT,
        )
        rebound: QeNscfSpectralData = replace(
            data.spectral,
            band_layout=QexsdBandLayout(lsda=False, noncolin=True, nbnd=6),
        )
        with pytest.raises(ValueError, match="must match the supplied parsed QEXSD"):
            replace(data, spectral=rebound)
