r"""Software verification of ``Wannier90TrialOrbitalOverlapParser``.

Evidence profile: claim_bearing

Bounded artifact scope: indexed Wannier90 ``.amn`` text adaptation.

Facet and represented meaning

The ActionObject maps band, trial-orbital, and k-point indices to matrices.

Intrinsic and cross-object scope

Complete indexed decoding is included; trial-orbital selection is separate.

VVUQ and scientific exclusions

These checks do not authenticate retained bytes or validate localization.
"""

import numpy as np
import pytest

from projectkoios.integrations.wannier90 import Wannier90TrialOrbitalOverlapParser

pytestmark = pytest.mark.software_verification
SUT = Wannier90TrialOrbitalOverlapParser


class TestWannier90TrialOrbitalOverlapParser:
    """Own parser evidence for native trial-orbital overlap matrices."""

    def test_method__parse__decodes_indexed_complex_amplitudes(self) -> None:
        """Evidence ID: SV-INTEGRATION-WANNIER90-009

        Requirement: ``.amn`` entries map band rows and trial-orbital columns.

        Method: Parse an authored complete identity-overlap text payload.

        Oracle: The expected identity matrix follows directly from explicit entries.

        Acceptance: A one-k-point two-band identity overlap is reconstructed.

        Interpretation: A pass verifies native index and complex-value adaptation.

        Limitations: No trial-orbital optimization or comparison is assessed.

        Provenance: The payload is an authored synthetic native-format fixture.
        """
        payload = b"""fixture
2 1 2
1 1 1 1.0 0.0
2 1 1 0.0 0.0
1 2 1 0.0 0.0
2 2 1 1.0 0.0
"""

        result = Wannier90TrialOrbitalOverlapParser(payload=payload).parse()

        assert result.kpoint_count == 1
        np.testing.assert_array_equal(result.matrices[0].magnitude, np.eye(2))
