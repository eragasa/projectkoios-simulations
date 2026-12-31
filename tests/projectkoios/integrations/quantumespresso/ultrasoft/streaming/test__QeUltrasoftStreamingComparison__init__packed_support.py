"""Only the streamed action has the larger row profile."""

from dataclasses import replace

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.ultrasoft.comparison import (
    QeUltrasoftReferenceComparison,
)
from projectkoios.integrations.quantumespresso.ultrasoft.streaming import (
    QeUltrasoftStreamingComparison,
)

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeUltrasoftStreamingComparison:
    @pytest.mark.parametrize("rows", [33, 2048], ids=["beyond-dense", "stream-limit"])
    def test__QeUltrasoftStreamingComparison__init__separate_row_limits(
        self, *, streaming: QeUltrasoftStreamingComparison, rows: int
    ) -> None:
        assert len(streaming.global_indices) == rows
        with pytest.raises(ValueError, match="4 to 32"):
            QeUltrasoftReferenceComparison(
                candidate_overlap=streaming.candidate_overlap,
                original_sites=streaming.original_sites,
                instrumented_sites=streaming.instrumented_sites,
                global_indices=streaming.global_indices,
            )

    def test__QeUltrasoftStreamingComparison__init__reject_oversized_basis(
        self, *, streaming: QeUltrasoftStreamingComparison
    ) -> None:
        source = streaming.candidate_overlap.sites[0]
        basis = replace(
            source.basis,
            miller_indices=np.arange(2049 * 3, dtype=np.int64).reshape(-1, 3),
        )
        site = replace(
            source,
            basis=basis,
            projectors=replace(
                source.projectors, magnitude=np.ones((2049, 2), dtype=np.complex128)
            ),
        )
        with pytest.raises(ValueError, match="4 to 2048"):
            replace(
                streaming,
                candidate_overlap=replace(streaming.candidate_overlap, sites=(site,)),
                original_sites=(site,),
                instrumented_sites=(site,),
                global_indices=np.arange(1, 2050, dtype=np.int64),
            )

    def test__QeUltrasoftStreamingComparison__init__independent_global_rank(
        self, *, streaming: QeUltrasoftStreamingComparison
    ) -> None:
        with pytest.raises(ValueError, match="Miller join"):
            replace(streaming, global_indices=streaming.global_indices[::-1])

    def test__QeUltrasoftStreamingComparison__init__preserve_factor_zero_sign(
        self, *, streaming: QeUltrasoftStreamingComparison
    ) -> None:
        first, second = streaming.instrumented_sites
        beta = first.projectors.magnitude.copy()
        assert beta[3, 0] == 0
        beta.imag[3, 0] = -0.0
        changed = replace(first, projectors=replace(first.projectors, magnitude=beta))
        with pytest.raises(ValueError, match="factor bytes"):
            replace(streaming, instrumented_sites=(changed, second))
