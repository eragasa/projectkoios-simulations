"""Correlate plane-wave dimensions with explicit native output channels."""

from dataclasses import replace

import pytest

from projectkoios.integrations.quantumespresso.pseudopotential import (
    QePwPseudopotential,
)
from projectkoios.integrations.quantumespresso.pw.data_extraction import (
    QePlaneWaveFrame,
    QePlaneWaveFrameExtractor,
    QeWavefunctionOverlapMetric,
    QexsdData,
)
from projectkoios.integrations.quantumespresso.qexsd.spectral import QexsdBandLayout
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from tests.projectkoios.integrations.quantumespresso.resources.qexsd_fixtures import (
    QEXSD_FIXTURES,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]

_COLLINEAR = QexsdBandLayout(lsda=True, noncolin=False, nbnd_up=6, nbnd_dw=6)
_SPINOR = QexsdBandLayout(lsda=False, noncolin=True, nbnd=12)


class TestQePlaneWaveFrameExtractor:
    """Hold XML row width fixed while varying independent frame dimensions."""

    def _frame(
        self, *, layout: QexsdBandLayout, channels: int, components: int
    ) -> QePlaneWaveFrame:
        """Supply a synthetic metadata-only frame, never a wavefunction.

        Parameters
        ----------
        layout, channels, components
            XML declarations and the independent requested frame dimensions.

        Returns
        -------
        QePlaneWaveFrame
            Correlated frame for a single reduced spatial point.
        """
        doc = replace(QEXSD_FIXTURES.plane_wave_frame_document(), band_layout=layout)
        pseudo = QePwPseudopotential(
            symbol="Si",
            exchange_correlation="PBE",
            formalism="ultrasoft",
            relativistic_treatment="scalar-relativistic",
            valence_electrons=4,
            calculator=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
            filename="Si.pbe-n-van.UPF",
            sha256="1" * 64,
            byte_size=100,
        )
        return QePlaneWaveFrameExtractor(
            duality_absolute_tolerance=1e-10, kpoint_reconstruction_tolerance=1e-12
        ).extract(
            qexsd=QexsdData.from_document(document=doc),
            pseudopotentials=(pseudo,),
            overlap_metric=QeWavefunctionOverlapMetric.ultrasoft_generalized,
            spin_channel_count=channels,
            spinor_component_count=components,
        )

    def test__QePlaneWaveFrameExtractor__extract__channel_width(self) -> None:
        """Do not mistake spinor components for separate band blocks."""
        assert self._frame(layout=_COLLINEAR, channels=2, components=1).band_count == 6
        assert self._frame(layout=_SPINOR, channels=1, components=2).band_count == 12

    @pytest.mark.adversarial
    @pytest.mark.parametrize(
        ("layout", "channels", "components", "reason"),
        [
            pytest.param(_COLLINEAR, 1, 1, "spin_channel_count", id="missing-channel"),
            pytest.param(
                _COLLINEAR, 2, 2, "spinor_component_count", id="extra-component"
            ),
            pytest.param(
                _SPINOR, 1, 1, "spinor_component_count", id="missing-component"
            ),
            pytest.param(
                replace(_COLLINEAR, nbnd_up=5, nbnd_dw=7),
                2,
                1,
                "equal channel widths",
                id="unequal-widths",
            ),
        ],
    )
    def test__QePlaneWaveFrameExtractor__extract__reject_mismatch(
        self, *, layout: QexsdBandLayout, channels: int, components: int, reason: str
    ) -> None:
        """Reject incompatible frame dimensions despite matching total widths.

        Parameters
        ----------
        layout, channels, components, reason
            Output metadata, claimed dimensions and expected mismatch.
        """
        with pytest.raises(ValueError, match=reason):
            self._frame(layout=layout, channels=channels, components=components)
