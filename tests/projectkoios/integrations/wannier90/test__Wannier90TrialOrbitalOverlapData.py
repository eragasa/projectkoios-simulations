r"""Software verification of ``Wannier90TrialOrbitalOverlapData``.

Evidence profile: claim_bearing

Bounded artifact scope: native Wannier90 trial-orbital overlap record invariants.

Facet and represented meaning

The DataObject retains homogeneous band-by-trial-orbital overlap matrices.

Intrinsic and cross-object scope

Matrix-shape correlation is included; trial-orbital quality is separate.

VVUQ and scientific exclusions

These checks do not execute Wannier90 or validate a trial-orbital choice.
"""

import numpy as np
import pytest

from projectkoios.integrations.wannier90 import Wannier90TrialOrbitalOverlapData
from projectkoios.physkit.units.quantities import ComplexMatrixQuantity, Unitless

pytestmark = pytest.mark.software_verification
SUT = Wannier90TrialOrbitalOverlapData


class TestWannier90TrialOrbitalOverlapData:
    """Own data-contract evidence for trial-orbital overlap matrices."""

    def test_constructor__matrices__requires_equal_shapes(self) -> None:
        """Evidence ID: SV-INTEGRATION-WANNIER90-010

        Requirement: Every point has the same band/trial-orbital dimensions.

        Method: Construct the record from two authored matrices with unequal shapes.

        Oracle: The homogeneous path contract independently requires equal shapes.

        Acceptance: Mismatched overlap matrix shapes raise ``ValueError``.

        Interpretation: A pass verifies cross-point dimension enforcement.

        Limitations: Trial-orbital completeness and suitability are not assessed.

        Provenance: The matrices are authored synthetic software fixtures.
        """
        with pytest.raises(ValueError, match="equal shape"):
            Wannier90TrialOrbitalOverlapData(
                (
                    ComplexMatrixQuantity(np.ones((2, 1)), Unitless()),
                    ComplexMatrixQuantity(np.ones((2, 2)), Unitless()),
                )
            )
