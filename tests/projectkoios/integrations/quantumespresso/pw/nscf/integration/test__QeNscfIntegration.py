from __future__ import annotations

import hashlib
from dataclasses import replace

import pytest

from projectkoios.integrations.quantumespresso.pw.inputfile.base import QeAtomicSpecies
from projectkoios.integrations.quantumespresso.pw.nscf.cards import (
    QeNscfDiagonalization,
    QeNscfOccupations,
    QeNscfVerbosity,
)
from projectkoios.integrations.quantumespresso.pw.nscf.configuration import (
    QeNscfKPoint,
    QePwNscfConfiguration,
)
from projectkoios.integrations.quantumespresso.pw.nscf.integration import (
    QeNscfIntegration,
)
from tests.projectkoios.integrations.quantumespresso.resources.qexsd_fixtures import (
    QEXSD_FIXTURES,
)

_STDOUT = b"Program PWSCF v.7.5\nnumber of k points= 2\nJOB DONE.\n"


class TestQeNscfIntegration:
    """Synthetic composition contracts; no calculator or scientific validation."""

    def _configuration(self) -> QePwNscfConfiguration:
        return QePwNscfConfiguration(
            species=(QeAtomicSpecies("Si", 28.086, "Si.UPF"),),
            kpoints=(
                QeNscfKPoint((0.0, 0.0, 0.0), 0.25),
                QeNscfKPoint((0.5, 0.0, 0.0), 0.75),
            ),
            band_count=2,
            wavefunction_cutoff_ry=40.0,
            charge_density_cutoff_ry=320.0,
            electronic_tolerance_ry=1.0e-8,
            occupations=QeNscfOccupations.fixed,
            verbosity=QeNscfVerbosity.high,
            iprint=2,
            diagonalization=QeNscfDiagonalization.conjugate_gradient,
            full_diagonalization_accuracy=True,
            prefix="synthetic",
            pseudo_dir="./",
            outdir="./tmp/",
            input_filename="pw.in",
            parent_saved_state_manifest_sha256="a" * 64,
        )

    def test_preserves_parsed_state_order_and_native_energy_units(self) -> None:
        document = QEXSD_FIXTURES.controlled_document()

        data = QeNscfIntegration(self._configuration()).extract(
            stdout_payload=_STDOUT,
            stderr_payload=b"",
            qexsd_document=document,
        )

        assert data.document is document
        assert data.k_points == ((0.0, 0.0, 0.0), (0.5, 0.0, 0.0))
        assert data.k_point_weights == (0.25, 0.75)
        assert data.eigenvalues == ((-1.0, 0.0), (-0.5, 0.5))
        assert data.occupations == ((1.0, 1.0), (1.0, 0.0))
        assert data.declared_unit_system_label == "Hartree atomic units"

    def test_preserves_exact_native_artifact_identity(self) -> None:
        document = QEXSD_FIXTURES.controlled_document()
        xml = QEXSD_FIXTURES.controlled_bytes("25.05.21")

        data = QeNscfIntegration(self._configuration()).extract(
            stdout_payload=_STDOUT,
            stderr_payload=b"",
            qexsd_document=document,
        )

        assert data.source_sha256 == hashlib.sha256(xml).hexdigest()
        assert data.source_byte_count == len(xml)
        assert data.stdout_artifact.relative_path == "pw.out"
        assert data.stdout_artifact.sha256 == hashlib.sha256(_STDOUT).hexdigest()
        assert data.stdout_artifact.byte_size == len(_STDOUT)
        assert data.execution is None

    def test_rejects_band_count_different_from_configuration(self) -> None:
        configuration = replace(self._configuration(), band_count=3)

        with pytest.raises(ValueError, match="band count disagrees"):
            QeNscfIntegration(configuration).extract(
                stdout_payload=_STDOUT,
                stderr_payload=b"",
                qexsd_document=QEXSD_FIXTURES.controlled_document(),
            )

    def test_rejects_kpoint_count_different_from_configuration(self) -> None:
        configuration = replace(
            self._configuration(),
            kpoints=(QeNscfKPoint((0.0, 0.0, 0.0), 1.0),),
        )

        with pytest.raises(ValueError, match="k-point count disagrees"):
            QeNscfIntegration(configuration).extract(
                stdout_payload=_STDOUT,
                stderr_payload=b"",
                qexsd_document=QEXSD_FIXTURES.controlled_document(),
            )

    def test_rejects_raw_xml_instead_of_nominal_parsed_document(self) -> None:
        with pytest.raises(TypeError, match="QexsdDocument"):
            QeNscfIntegration(self._configuration()).extract(
                stdout_payload=_STDOUT,
                stderr_payload=b"",
                qexsd_document=QEXSD_FIXTURES.controlled_bytes("25.05.21"),  # type: ignore[arg-type]
            )

    @pytest.mark.parametrize(
        "field_name", ("k_points", "k_point_weights", "eigenvalues", "occupations")
    )
    def test_rejects_reordered_spectral_rows_under_unchanged_source_identity(
        self, *, field_name: str
    ) -> None:
        """Reject permutation of one native array under the original digest.

        Parameters
        ----------
        field_name
            Array to reverse while keeping all other observations fixed.
        """
        data = QeNscfIntegration(self._configuration()).extract(
            stdout_payload=_STDOUT,
            stderr_payload=b"",
            qexsd_document=QEXSD_FIXTURES.controlled_document(),
        )
        assert data.occupations is not None
        match field_name:
            case "k_points":
                substituted = replace(data.spectral, k_points=data.k_points[::-1])
            case "k_point_weights":
                substituted = replace(
                    data.spectral, k_point_weights=data.k_point_weights[::-1]
                )
            case "eigenvalues":
                substituted = replace(data.spectral, eigenvalues=data.eigenvalues[::-1])
            case "occupations":
                substituted = replace(data.spectral, occupations=data.occupations[::-1])
            case _:
                pytest.fail(f"unknown spectral field: {field_name}")

        with pytest.raises(ValueError, match="spectral data.*parsed QEXSD"):
            replace(data, spectral=substituted)

    def test_rejects_relabelled_native_energy_units(self) -> None:
        data = QeNscfIntegration(self._configuration()).extract(
            stdout_payload=_STDOUT,
            stderr_payload=b"",
            qexsd_document=QEXSD_FIXTURES.controlled_document(),
        )
        substituted = replace(data.spectral, declared_unit_system_label="eV")

        with pytest.raises(ValueError, match="spectral data.*parsed QEXSD"):
            replace(data, spectral=substituted)

    def test_rejects_source_byte_count_different_from_parsed_document(self) -> None:
        data = QeNscfIntegration(self._configuration()).extract(
            stdout_payload=_STDOUT,
            stderr_payload=b"",
            qexsd_document=QEXSD_FIXTURES.controlled_document(),
        )
        substituted = replace(
            data.spectral, source_byte_count=data.source_byte_count + 1
        )

        with pytest.raises(ValueError, match="spectral data.*parsed QEXSD"):
            replace(data, spectral=substituted)
