"""Verify that a band path retains channel identity instead of energy rank."""

from __future__ import annotations

from dataclasses import replace

import pytest

from projectkoios.integrations.quantumespresso.pw.bands.data_extraction import (
    QeBandsDataError,
    QeBandsDataExtractor,
)
from projectkoios.integrations.quantumespresso.pw.bands.path import (
    QeBandsPathSamplingPlan,
)
from projectkoios.integrations.quantumespresso.pw.data_extraction.qexsd import QexsdData
from projectkoios.integrations.quantumespresso.qexsd.records import QexsdDocument
from projectkoios.integrations.quantumespresso.qexsd.spectral import QexsdBandLayout
from projectkoios.simulations.dft.electronic import DftSpinMode, DftSpinTreatment
from projectkoios.simulations.dft.pw.bands import (
    BandDiagramData,
    BandPath,
    BandPathBranch,
    BandPathCoordinateSystem,
    BandPathVertex,
    PwDftBandsSimulation,
)
from tests.projectkoios.integrations.quantumespresso.resources.qexsd_fixtures import (
    QEXSD_FIXTURES,
)
from tests.projectkoios.simulations.dft.pw.support import resolved_pw_dft_simulation

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


_UNPOLARIZED: DftSpinTreatment = DftSpinTreatment()
_COLLINEAR: DftSpinTreatment = DftSpinTreatment(
    mode=DftSpinMode.COLLINEAR, constrain_spin_channel_difference=True
)
_NONCOLLINEAR: DftSpinTreatment = DftSpinTreatment(mode=DftSpinMode.NONCOLLINEAR)
_SOC: DftSpinTreatment = DftSpinTreatment(
    mode=DftSpinMode.SPIN_ORBIT, spin_quantization_axis=(0.0, 0.0, 1.0)
)
_SCALAR: QexsdBandLayout = QexsdBandLayout(lsda=False, noncolin=False, nbnd=2)
_LSDA: QexsdBandLayout = QexsdBandLayout(
    lsda=True, noncolin=False, nbnd_up=1, nbnd_dw=1
)
_SPINOR: QexsdBandLayout = QexsdBandLayout(lsda=False, noncolin=True, nbnd=2)


class TestQeBandsDataExtractor:
    """Use three spatial samples where channel ordering changes."""

    def _plan(
        self, *, data: QexsdData, spin: DftSpinTreatment
    ) -> QeBandsPathSamplingPlan:
        """Match the reduced fixture's straight segment in its own cell.

        Parameters
        ----------
        data
            Parsed cell defining the path basis.
        spin
            Calculation intent supplied independently of the XML layout.

        Returns
        -------
        QeBandsPathSamplingPlan
            Gamma to X with one interior point.
        """
        path: BandPath = BandPath(
            branches=(
                BandPathBranch(
                    vertices=(
                        BandPathVertex(label="G", coordinates=(0.0, 0.0, 0.0)),
                        BandPathVertex(label="X", coordinates=(0.5, 0.0, 0.0)),
                    )
                ),
            ),
            coordinate_system=BandPathCoordinateSystem.reciprocal_fractional,
            convention="test path",
        )
        return QeBandsPathSamplingPlan(
            calculation=PwDftBandsSimulation(
                simulation=resolved_pw_dft_simulation(
                    unit_cell=data.final_structure.unit_cell, spin=spin
                ),
                path=path,
            ),
            points_per_segment=2,
        )

    def test__QeBandsDataExtractor__extract__crossing(self) -> None:
        """Split both arrays along the same boundary, without sorting."""
        doc: QexsdDocument = replace(
            QEXSD_FIXTURES.bands_document(),
            band_count=4,
            band_layout=QexsdBandLayout(
                lsda=True, noncolin=False, nbnd_up=2, nbnd_dw=2
            ),
            eigenvalues=(
                (-1.0, 2.0, 0.0, 3.0),
                (0.0, 4.0, -2.0, 1.0),
                (1.0, 2.0, -3.0, 5.0),
            ),
            occupations=(
                (1.0, 0.0, 0.5, 0.0),
                (0.0, 0.0, 1.0, 0.25),
                (0.0, 0.0, 1.0, 0.0),
            ),
        )
        data: QexsdData = QexsdData.from_document(document=doc)
        extractor: QeBandsDataExtractor = QeBandsDataExtractor(
            coordinate_tolerance=1e-10, cell_tolerance=1e-7
        )
        plan: QeBandsPathSamplingPlan = self._plan(data=data, spin=_COLLINEAR)
        diagram: BandDiagramData = extractor.extract(
            qexsd=data, sampling_plan=plan, expected_band_count=2
        ).diagram
        assert (diagram.spin_count, diagram.band_count) == (2, 2)
        assert diagram.occupations == (
            ((1, 0), (0, 0), (0, 0)),
            ((0.5, 0), (1, 0.25), (1, 0)),
        )
        # Only channel placement is under test; factor out the common energy unit.
        up, down = diagram.energies_ev
        unit = up[2][0]
        assert unit > 0
        assert up == ((-unit, 2 * unit), (0, 4 * unit), (unit, 2 * unit))
        assert down == ((0, 3 * unit), (-2 * unit, unit), (-3 * unit, 5 * unit))
        with pytest.raises(QeBandsDataError, match="band count disagrees"):
            extractor.extract(qexsd=data, sampling_plan=plan, expected_band_count=4)

    def test__QeBandsDataExtractor__extract__unequal_channels(self) -> None:
        """Do not pad unequal channels to fit a rectangular diagram."""
        doc: QexsdDocument = replace(
            QEXSD_FIXTURES.bands_document(),
            band_layout=QexsdBandLayout(
                lsda=True, noncolin=False, nbnd_up=1, nbnd_dw=2
            ),
            band_count=3,
            eigenvalues=((0.0, -1.0, 1.0),) * 3,
            occupations=None,
        )
        data: QexsdData = QexsdData.from_document(document=doc)
        extractor: QeBandsDataExtractor = QeBandsDataExtractor(
            coordinate_tolerance=1e-10, cell_tolerance=1e-7
        )
        with pytest.raises(QeBandsDataError, match="equal channel widths"):
            extractor.extract(
                qexsd=data, sampling_plan=self._plan(data=data, spin=_COLLINEAR)
            )

    @pytest.mark.adversarial
    @pytest.mark.parametrize(
        ("layout", "spin"),
        [
            pytest.param(_LSDA, _UNPOLARIZED, id="lsda-as-unpolarized"),
            pytest.param(_LSDA, _NONCOLLINEAR, id="lsda-as-spinor"),
            pytest.param(_SCALAR, _COLLINEAR, id="scalar-as-collinear"),
            pytest.param(_SCALAR, _NONCOLLINEAR, id="scalar-as-spinor"),
            pytest.param(_SPINOR, _UNPOLARIZED, id="spinor-as-scalar"),
            pytest.param(_SPINOR, _COLLINEAR, id="spinor-as-collinear"),
            pytest.param(replace(_SPINOR, spinorbit=False), _SOC, id="missing-soc"),
            pytest.param(
                replace(_SPINOR, spinorbit=True), _NONCOLLINEAR, id="unexpected-soc"
            ),
        ],
    )
    def test__QeBandsDataExtractor__extract__spin_mismatch(
        self, *, layout: QexsdBandLayout, spin: DftSpinTreatment
    ) -> None:
        """Reject contradictory spin metadata even with identical total widths.

        Parameters
        ----------
        layout, spin
            Explicit output flags and incompatible calculation intent.
        """
        doc: QexsdDocument = replace(
            QEXSD_FIXTURES.bands_document(), band_layout=layout
        )
        data: QexsdData = QexsdData.from_document(document=doc)
        plan: QeBandsPathSamplingPlan = self._plan(data=data, spin=spin)
        extractor: QeBandsDataExtractor = QeBandsDataExtractor(
            coordinate_tolerance=1e-10, cell_tolerance=1e-7
        )
        with pytest.raises(QeBandsDataError, match="spin layout disagrees"):
            extractor.extract(qexsd=data, sampling_plan=plan)

    @pytest.mark.parametrize(
        ("layout", "spin"),
        [
            pytest.param(_SCALAR, _UNPOLARIZED, id="scalar"),
            pytest.param(_SPINOR, _NONCOLLINEAR, id="unspecified-soc"),
            pytest.param(_SPINOR, _SOC, id="unspecified-soc-with-axis"),
            pytest.param(replace(_SPINOR, spinorbit=True), _SOC, id="soc"),
            pytest.param(replace(_SPINOR, spinorbit=False), _NONCOLLINEAR, id="no-soc"),
            pytest.param(
                QexsdBandLayout(lsda=None, noncolin=None, nbnd=2),
                _NONCOLLINEAR,
                id="legacy-not-assumed-scalar",
            ),
        ],
    )
    def test__QeBandsDataExtractor__extract__single_block_intent(
        self, *, layout: QexsdBandLayout, spin: DftSpinTreatment
    ) -> None:
        """Bind compatible intent without inventing omitted output flags.

        Parameters
        ----------
        layout, spin
            One native block and a compatible simulation spin declaration.
        """
        doc: QexsdDocument = replace(
            QEXSD_FIXTURES.bands_document(), band_layout=layout
        )
        data: QexsdData = QexsdData.from_document(document=doc)
        plan: QeBandsPathSamplingPlan = self._plan(data=data, spin=spin)
        extractor: QeBandsDataExtractor = QeBandsDataExtractor(
            coordinate_tolerance=1e-10, cell_tolerance=1e-7
        )
        diagram: BandDiagramData = extractor.extract(
            qexsd=data, sampling_plan=plan, expected_band_count=2
        ).diagram
        assert diagram.calculation == plan.calculation
        assert (diagram.spin_count, diagram.band_count) == (1, 2)
