"""Common facade over a supplied parsed QEXSD document record."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from projectkoios.integrations.quantumespresso.pw.relaxation.structure import (
    QexsdFinalStructure,
    QexsdFinalStructureExtractor,
)
from projectkoios.integrations.quantumespresso.qexsd.records import QexsdDocument
from projectkoios.integrations.quantumespresso.qexsd.spectral import QexsdBandLevel


@dataclass(frozen=True, slots=True)
class QexsdData:
    """Retain a parsed QEXSD document and its interpreted final structure."""

    document: QexsdDocument
    final_structure: QexsdFinalStructure

    def __post_init__(self) -> None:
        if type(self.document) is not QexsdDocument:
            raise TypeError("document must be a QexsdDocument")
        if type(self.final_structure) is not QexsdFinalStructure:
            raise TypeError("final_structure must be QexsdFinalStructure")
        for document_name, structure_value in (
            ("source_path", self.final_structure.source_path),
            ("source_sha256", self.final_structure.source_sha256),
            ("source_byte_count", self.final_structure.source_byte_count),
            ("qexsd_version", self.final_structure.qexsd_version),
            ("exit_status", self.final_structure.exit_status),
        ):
            if getattr(self.document, document_name) != structure_value:
                raise ValueError(
                    f"QEXSD document and final structure disagree on {document_name}"
                )

    def energy_ordered_levels(
        self, *, k_point_index: int
    ) -> tuple[QexsdBandLevel, ...]:
        """Rank native levels at one spatial point, breaking ties in XML order.

        This view neither expands scalar levels nor selects a filling or gap.
        A caller must establish that a common energy ordering is appropriate.
        """
        layout = self.document.band_layout
        if layout.lsda is None:
            raise ValueError("energy ranking requires explicit QEXSD spin flags")
        levels = self.document.native_levels(k_point_index=k_point_index)
        for left, right in pairwise(levels):
            if left.channel is right.channel and left.eigenvalue > right.eigenvalue:
                raise ValueError(f"unordered {left.channel} eigenvalue block")
        if not layout.lsda:
            return levels
        return tuple(sorted(levels, key=lambda level: level.eigenvalue))

    @classmethod
    def from_document(cls, document: QexsdDocument) -> QexsdData:
        """Interpret the final structure while retaining the supplied document."""
        return cls(
            document=document,
            final_structure=QexsdFinalStructureExtractor(document).extract(),
        )
