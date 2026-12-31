"""Verify QeWavefunctionDecoder with a synthetic full-complex saved point.

This is software verification of ordered bytes, typed quantities and source
association, not a QE execution, native gauge qualification or metric check.
"""

from __future__ import annotations

import hashlib
import math
import struct
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from projectkoios.integrations.quantumespresso.saved_state import (
    QeSavedStateCalculation,
    QeSavedStateManifestBuilder,
    QeSavedStateManifestJsonCodec,
    QeSavedStatePseudopotential,
)
from projectkoios.integrations.quantumespresso.wavefunction import QeWavefunctionDecoder
from projectkoios.physkit.units import (
    ComplexMatrixQuantity,
    MatrixQuantity,
    PhysicalUnit,
    ScalarQuantity,
    Unitless,
    VectorQuantity,
)

from ..resources.qexsd_fixtures import CONTROLLED_QEXSD_250521

pytestmark = [pytest.mark.integration, pytest.mark.software_verification]


class TestQeWavefunctionDecoder:
    """Exercise the public decoder with independent entry and failure oracles."""

    def _wavefunction(self) -> bytes:
        """Specify six records with literal markers, signed triples and two bands.

        Returns
        -------
        bytes
            A 312-byte fixture with three packed rows but a distinct ngw.
            Real/imaginary pairs are written as separate binary64 values.
        """
        return b"".join(
            (
                struct.pack("<ii3diidi", 44, 2, 1.0, 0.0, 0.0, 1, 0, 1.0, 44),
                struct.pack("<6i", 16, 7, 3, 1, 2, 16),
                struct.pack("<i9di", 72, 2, 0.5, 0, 0, 2, 0, 0, 0, 2, 72),
                struct.pack("<11i", 36, 1, -2, 0, 0, 0, 0, -1, 4, 2, 36),
                struct.pack("<i6di", 48, 1, -2, 3, 4, -5, 6, 48),
                struct.pack("<i6di", 48, -7, 8, 9, -10, 11, 12, 48),
            )
        )

    def _xml(self) -> bytes:
        """Add explicit profile metadata to the maintained two-point fixture.

        Returns
        -------
        bytes
            Synthetic XML with different row counts, a skew axis and a scale
            of exactly two in binary64. Point two is not the origin.
        """
        return (
            CONTROLLED_QEXSD_250521.replace(b"alat='1.0'", b"alat='3.141592653589793'")
            .replace(b"<b1>1 0 0", b"<b1>1 0.25 0")
            .replace(
                b"<output>",
                b"<input><control_variables><calculation>nscf</calculation>"
                b"</control_variables></input><output>",
            )
            .replace(
                b"<band_structure>",
                b"<band_structure><lsda>false</lsda>"
                b"<noncolin>false</noncolin><spinorbit>false</spinorbit>",
            )
            .replace(b"</k_point>", b"</k_point><npw>3</npw>")
            .replace(b"<npw>3</npw>", b"<npw>5</npw>", 1)
        )

    def _decoder(
        self, *, root: Path, wave: bytes, xml: bytes, tolerance: float = 0.0
    ) -> QeWavefunctionDecoder:
        """Bind deliberately chosen bytes before the decoder sees any paths.

        Parameters
        ----------
        root, wave, xml
            Isolated test directory and exact synthetic source payloads.
        tolerance
            Inclusive absolute bound in inverse bohr, zero for exact cases.

        Returns
        -------
        QeWavefunctionDecoder
            Point-two action with an authenticated synthetic manifest. File
            contents need not conform to the decoder profile for negative cases.
        """
        saved = root / "system.save"
        saved.mkdir()
        (saved / "data-file-schema.xml").write_bytes(xml)
        (saved / "wfc2.dat").write_bytes(wave)
        (saved / "charge-density.dat").write_bytes(b"density")
        (saved / "Si.UPF").write_bytes(b"pseudo")
        manifest = QeSavedStateManifestBuilder().build(
            source_root=root,
            prefix="system",
            calculation=QeSavedStateCalculation.nscf,
            producer_version="7.5",
            executable_sha256="a" * 64,
            input_sha256="b" * 64,
            structure_id="synthetic",
            structure_sha256="c" * 64,
            pseudopotentials=(
                QeSavedStatePseudopotential(
                    symbol="Si",
                    filename="Si.UPF",
                    sha256=hashlib.sha256(b"pseudo").hexdigest(),
                    byte_size=6,
                ),
            ),
        )
        payload = QeSavedStateManifestJsonCodec().dumps(manifest=manifest)
        return QeWavefunctionDecoder(
            source_root=root,
            manifest_bytes=payload,
            manifest_sha256=hashlib.sha256(payload).hexdigest(),
            point_index=2,
            coordinate_tolerance=ScalarQuantity(
                magnitude=tolerance, unit=PhysicalUnit("1/bohr")
            ),
        )

    def test__QeWavefunctionDecoder__execute__file_order(
        self, *, tmp_path: Path
    ) -> None:
        """Preserve exact Miller rows and complex band columns without normalization.

        Parameters
        ----------
        tmp_path
            Isolated synthetic saved state with no source files outside the test.
        """
        wave = self._wavefunction()
        xml = self._xml()
        decoder = self._decoder(root=tmp_path, wave=wave, xml=xml)
        point = decoder.execute()
        assert point.artifact.byte_size == len(wave) == 312
        assert point.artifact.sha256 == hashlib.sha256(wave).hexdigest()
        assert point.document.source_sha256 == hashlib.sha256(xml).hexdigest()
        assert (
            point.manifest_sha256 == hashlib.sha256(decoder.manifest_bytes).hexdigest()
        )
        assert point.point_index == 2 and point.plane_wave_counts == (5, 3)
        assert (point.ngw, point.igwx, point.npol, point.nbnd) == (7, 3, 1, 2)
        assert point.ispin == 1 and point.gamma_only is False and point.scalef == 1.0
        np.testing.assert_array_equal(
            point.miller_indices,
            np.array([[1, -2, 0], [0, 0, 0], [-1, 4, 2]], dtype=np.int64),
            strict=True,
        )
        assert type(point.coefficients) is ComplexMatrixQuantity
        assert point.coefficients.unit == Unitless()
        np.testing.assert_array_equal(
            point.coefficients.magnitude,
            np.array(
                [[1 - 2j, -7 + 8j], [3 + 4j, 9 - 10j], [-5 + 6j, 11 + 12j]],
                dtype=np.complex128,
            ),
            strict=True,
        )

    def test__QeWavefunctionDecoder__execute__coordinate_units(
        self, *, tmp_path: Path
    ) -> None:
        """Preserve the nonsymmetric basis as columns and signed residuals at the bound.

        Parameters
        ----------
        tmp_path
            Temporary occurrence with independently shifted point and axis.
        """
        step = 2.0**-40
        payload = bytearray(self._wavefunction())
        struct.pack_into("<d", payload, 8, 1.0 - step)
        struct.pack_into("<d", payload, 88, 0.5 + step)
        decoder = self._decoder(
            root=tmp_path, wave=bytes(payload), xml=self._xml(), tolerance=step
        )
        point = decoder.execute()
        unit = PhysicalUnit("1/bohr")
        assert point.reciprocal_scale == ScalarQuantity(magnitude=2.0, unit=unit)
        assert point.coordinate_tolerance == ScalarQuantity(magnitude=step, unit=unit)
        assert (
            type(point.wavevector) is type(point.wavevector_residual) is VectorQuantity
        )
        assert point.wavevector.unit == point.wavevector_residual.unit == unit
        assert (
            type(point.reciprocal_vectors)
            is type(point.reciprocal_residuals)
            is MatrixQuantity
        )
        assert point.reciprocal_vectors.unit == point.reciprocal_residuals.unit == unit
        np.testing.assert_array_equal(
            point.wavevector.magnitude, [1.0 - step, 0.0, 0.0]
        )
        np.testing.assert_array_equal(
            point.wavevector_residual.magnitude, [-step, 0.0, 0.0]
        )
        np.testing.assert_array_equal(
            point.reciprocal_vectors.magnitude,
            [[2, 0, 0], [0.5 + step, 2, 0], [0, 0, 2]],
        )
        np.testing.assert_array_equal(
            point.reciprocal_residuals.magnitude, [[0, 0, 0], [step, 0, 0], [0, 0, 0]]
        )
        assert point.document.k_points[1] == (0.5, 0.0, 0.0)

    def test__QeWavefunctionDecoder__execute__immutable_storage(
        self, *, tmp_path: Path
    ) -> None:
        """Reject re-enabling writes on every decoded numerical array.

        Parameters
        ----------
        tmp_path
            Temporary root for the decoder's filesystem boundary.
        """
        point = self._decoder(
            root=tmp_path, wave=self._wavefunction(), xml=self._xml()
        ).execute()
        for array in (
            point.coefficients.magnitude,
            point.miller_indices,
            point.wavevector.magnitude,
            point.reciprocal_vectors.magnitude,
            point.wavevector_residual.magnitude,
            point.reciprocal_residuals.magnitude,
        ):
            with pytest.raises(ValueError, match="WRITEABLE"):
                array.setflags(write=True)

    @pytest.mark.parametrize(
        "filename",
        [
            pytest.param("wfc2.dat", id="coefficients"),
            pytest.param("data-file-schema.xml", id="xml"),
            pytest.param("Si.UPF", id="pseudopotential"),
            pytest.param("charge-density.dat", id="density"),
        ],
    )
    def test__QeWavefunctionDecoder__execute__changed_artifact(
        self, *, tmp_path: Path, filename: str
    ) -> None:
        """Reject a same-length artifact change after the manifest was bound.

        Parameters
        ----------
        tmp_path, filename
            Temporary saved state and the selected payload to corrupt.
        """
        decoder = self._decoder(
            root=tmp_path, wave=self._wavefunction(), xml=self._xml()
        )
        path = tmp_path / "system.save" / filename
        original = path.read_bytes()
        path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        with pytest.raises(ValueError, match="artifact hash mismatch"):
            decoder.execute()

    def test__QeWavefunctionDecoder__execute__missing_point(
        self, *, tmp_path: Path
    ) -> None:
        """Never substitute a different wavefunction for a missing point.

        Parameters
        ----------
        tmp_path
            State with two XML entries but only point two in the manifest.
        """
        decoder = self._decoder(
            root=tmp_path, wave=self._wavefunction(), xml=self._xml()
        )
        with pytest.raises(ValueError, match="missing declared wavefunction"):
            replace(decoder, point_index=1).execute()

    @pytest.mark.parametrize(
        ("offset", "replacement", "reason"),
        [
            pytest.param(0, struct.pack(">i", 44), "marker", id="wrong-endian"),
            pytest.param(48, struct.pack("<i", -44), "marker", id="continued-record"),
            pytest.param(308, struct.pack("<i", 47), "marker", id="last-trailer"),
            pytest.param(4, struct.pack("<i", 1), "point number", id="swapped-point"),
            pytest.param(32, struct.pack("<i", 2), "spin", id="other-spin"),
            pytest.param(36, struct.pack("<i", 1), "packing", id="gamma-only"),
            pytest.param(40, struct.pack("<d", 2), "scale", id="nonunit-scale"),
            pytest.param(64, struct.pack("<i", 2), "spin", id="spinor"),
            pytest.param(56, struct.pack("<i", 0), "profile limits", id="zero-ngw"),
            pytest.param(
                60, struct.pack("<i", 2**31 - 1), "profile limits", id="excessive-rows"
            ),
            pytest.param(
                60,
                struct.pack("<3i", 65536, 1, 17),
                "profile limits",
                id="excessive-product",
            ),
            pytest.param(
                60, struct.pack("<i", 7), "dimensions disagree", id="ngw-as-length"
            ),
            pytest.param(
                68, struct.pack("<i", 1), "dimensions disagree", id="wrong-band-count"
            ),
            pytest.param(
                8, struct.pack("<d", math.inf), "finite vector", id="nonfinite-point"
            ),
            pytest.param(
                88, struct.pack("<d", math.nan), "finite matrix", id="nonfinite-axis"
            ),
            pytest.param(
                8,
                struct.pack("<d", math.nextafter(1.0, 2.0)),
                "coordinates disagree",
                id="point-outside-zero-bound",
            ),
            pytest.param(
                88, struct.pack("<d", 0.0), "coordinates disagree", id="wrong-basis"
            ),
            pytest.param(160, bytes(12), "duplicate Miller", id="repeated-label"),
            pytest.param(204, bytes(48), "nonzero", id="empty-first-band"),
            pytest.param(
                300, struct.pack("<d", math.nan), "finite", id="last-imaginary-nan"
            ),
        ],
    )
    def test__QeWavefunctionDecoder__execute__binary_profile(
        self, *, tmp_path: Path, offset: int, replacement: bytes, reason: str
    ) -> None:
        """Reject authenticated but incompatible binary fields without returning bands.

        Parameters
        ----------
        tmp_path, offset, replacement, reason
            Root, field offset, substituted bytes and expected rejection.
        """
        wave = self._wavefunction()
        changed = wave[:offset] + replacement + wave[offset + len(replacement) :]
        decoder = self._decoder(root=tmp_path, wave=changed, xml=self._xml())
        with pytest.raises(ValueError, match=reason):
            decoder.execute()

    @pytest.mark.parametrize(
        ("length", "extra", "reason"),
        [
            pytest.param(12, b"", "truncated", id="short-header"),
            pytest.param(311, b"", "byte count", id="incomplete-band"),
            pytest.param(312, b"!", "byte count", id="trailing-byte"),
        ],
    )
    def test__QeWavefunctionDecoder__execute__exact_length(
        self, *, tmp_path: Path, length: int, extra: bytes, reason: str
    ) -> None:
        """Reject an incorrect total length even when the manifest agrees.

        Parameters
        ----------
        tmp_path, length, extra, reason
            Temporary root, retained prefix length, suffix and expected failure.
        """
        wave = self._wavefunction()[:length] + extra
        with pytest.raises(ValueError, match=reason):
            self._decoder(root=tmp_path, wave=wave, xml=self._xml()).execute()

    def test__QeWavefunctionDecoder__execute__full_complex_gamma(
        self, *, tmp_path: Path
    ) -> None:
        """Distinguish zero wavevector from reduced Gamma-only storage.

        Parameters
        ----------
        tmp_path
            Temporary state with full complex bands at zero wavevector.
        """
        wave = self._wavefunction()
        xml = self._xml().replace(b">0.5 0 0</k_point>", b">0 0 0</k_point>")
        point = self._decoder(
            root=tmp_path, wave=wave[:8] + bytes(8) + wave[16:], xml=xml
        ).execute()
        assert point.gamma_only is False
        np.testing.assert_array_equal(point.wavevector.magnitude, np.zeros(3))
        assert point.coefficients.magnitude[2, 1] == 11 + 12j

    def test__QeWavefunctionDecoder__execute__scale_overflow(
        self, *, tmp_path: Path
    ) -> None:
        """Do not admit a nonfinite scaled XML component as a small discrepancy.

        Parameters
        ----------
        tmp_path
            Temporary state with a finite XML value that overflows on scaling.
        """
        xml = self._xml().replace(b">0.5 0 0</k_point>", b">1e308 0 0</k_point>")
        decoder = self._decoder(root=tmp_path, wave=self._wavefunction(), xml=xml)
        with pytest.raises(FloatingPointError, match="overflow"):
            decoder.execute()

    @pytest.mark.parametrize(
        ("original", "replacement", "reason"),
        [
            pytest.param(b"25.05.21", b"23.03.10", "profile", id="earlier-schema"),
            pytest.param(b">nscf<", b">scf<", "NSCF", id="other-calculation"),
            pytest.param(
                b"</input>",
                b"<spin><lsda>true</lsda></spin></input>",
                "lsda",
                id="inconsistent-input-spin",
            ),
            pytest.param(b"7.5", b"7.4", "profile", id="producer-version"),
            pytest.param(
                b"Hartree atomic units", b"unknown", "profile", id="unit-system"
            ),
            pytest.param(
                b"Si.UPF", b"alternate.UPF", "pseudopotentials differ", id="other-upf"
            ),
            pytest.param(b"<lsda>false</lsda>", b"", "lsda", id="missing-spin-flag"),
            pytest.param(
                b"<noncolin>false", b"<noncolin>true", "noncolin", id="noncollinear"
            ),
            pytest.param(
                b"<spinorbit>false", b"<spinorbit>true", "spinorbit", id="spin-orbit"
            ),
            pytest.param(
                b"<lsda>", b"<lsda>false</lsda><lsda>", "lsda", id="duplicate-flag"
            ),
            pytest.param(b"<npw>5</npw>", b"", "npw", id="missing-other-point-count"),
            pytest.param(b"<npw>3", b"<npw>3</npw><npw>3", "npw", id="duplicate-count"),
            pytest.param(b"<npw>3", b"<npw>0", "npw", id="zero-count"),
            pytest.param(b"<npw>3", b"<npw>3.0", "npw", id="fractional-syntax"),
            pytest.param(
                b"<npw>3", b"<npw>4", "dimensions disagree", id="wrong-point-count"
            ),
        ],
    )
    def test__QeWavefunctionDecoder__execute__xml_profile(
        self, *, tmp_path: Path, original: bytes, replacement: bytes, reason: str
    ) -> None:
        """Reject contradictory or insufficient metadata in the bound XML.

        Parameters
        ----------
        tmp_path, original, replacement, reason
            Temporary root, original XML fragment, mutation and expected rejection.
        """
        xml = self._xml()
        assert original in xml
        decoder = self._decoder(
            root=tmp_path,
            wave=self._wavefunction(),
            xml=xml.replace(original, replacement, 1),
        )
        with pytest.raises(ValueError, match=reason):
            decoder.execute()
