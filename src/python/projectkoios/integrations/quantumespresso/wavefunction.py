"""Decode one full-complex scalar PWSCF 7.5 NSCF point in saved order.

This bounded binary profile does not reconstruct a metric, qualify the phase
against a second reader, or invoke Quantum ESPRESSO.
"""

from __future__ import annotations

import hashlib
import math
import re
import struct
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import numpy as np

from projectkoios.numerics.numpy.typing import Complex128Array, Float64Array, Int64Array
from projectkoios.numerics.numpy.validation import immutable_int64_array
from projectkoios.numerics.validation import (
    exact_nonnegative_float,
    exact_positive_integer,
)
from projectkoios.physkit.units import (
    ComplexMatrixQuantity,
    MatrixQuantity,
    PhysicalUnit,
    ScalarQuantity,
    Unitless,
    VectorQuantity,
)

from .qexsd.parsing import QuantumEspressoXsdDocumentParser
from .qexsd.records import QexsdDocument, QexsdSource
from .saved_state import (
    QeSavedStateArtifact,
    QeSavedStateArtifactRole,
    QeSavedStateCalculation,
    QeSavedStateManifest,
    QeSavedStateManifestJsonCodec,
    QeSavedStateManifestVerifier,
)

_INVERSE_BOHR = PhysicalUnit(expression="1/bohr")


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class _DecodedWavefunction:
    """Detached native data and signed binary-minus-scaled-XML discrepancies.

    Coefficients are dimensionless, indexed by Miller row then band. Native
    reciprocal vectors are consecutive columns, so the row wavevector is k + Bm.
    The one-based point number selects ``document.k_points[point_index - 1]``.
    """

    manifest_sha256: str
    artifact: QeSavedStateArtifact
    document: QexsdDocument
    point_index: int
    plane_wave_counts: tuple[int, ...]
    ngw: int
    igwx: int
    nbnd: int
    ispin: int
    gamma_only: bool
    scalef: float
    npol: int
    wavevector: VectorQuantity
    reciprocal_vectors: MatrixQuantity
    reciprocal_scale: ScalarQuantity
    wavevector_residual: VectorQuantity
    reciprocal_residuals: MatrixQuantity
    coordinate_tolerance: ScalarQuantity
    miller_indices: Int64Array
    coefficients: ComplexMatrixQuantity


@dataclass(slots=True)
class _WavefunctionRecords:
    """Consume paired, positive little-endian int32 record lengths in order."""

    payload: bytes
    offset: int = 0

    def take(self, *, size: int) -> memoryview:
        """Return the next exact payload without trusting a file-supplied size."""
        start = self.offset + 4
        end = start + size
        if end + 4 > len(self.payload):
            raise ValueError("truncated wavefunction record")
        if (
            struct.unpack_from("<i", self.payload, self.offset)[0] != size
            or struct.unpack_from("<i", self.payload, end)[0] != size
        ):
            raise ValueError("wavefunction record marker mismatch")
        self.offset = end + 4
        return memoryview(self.payload)[start:end]


@dataclass(frozen=True, slots=True, kw_only=True)
class QeWavefunctionDecoder:
    """Correlate one saved coefficient matrix with its NSCF occurrence.

    Parameters
    ----------
    source_root
        Directory containing the declared ``prefix.save`` tree.
    manifest_bytes, manifest_sha256
        Exact saved-state manifest bytes and independently supplied lowercase
        SHA-256. The caller owns trust in this identity.
    point_index
        Positive one-based built-in integer in the signed int32 range.
    coordinate_tolerance
        ScalarQuantity with a nonnegative binary64 magnitude and explicit
        PhysicalUnit("1/bohr"). Inclusive absolute component bound for the
        point and each reciprocal vector. No scientific tolerance is implied.
        Nonfinite arithmetic is rejected.

    Notes
    -----
    The profile bounds input bytes and matrix dimensions before unpacking.
    Boolean and string substitutes for numeric parameters are rejected.
    """

    source_root: Path
    manifest_bytes: bytes
    manifest_sha256: str
    point_index: int
    coordinate_tolerance: ScalarQuantity

    _MAX_ROWS: ClassVar[int] = 65_536
    _MAX_BANDS: ClassVar[int] = 4096
    _MAX_COEFFICIENTS: ClassVar[int] = 1_048_576

    def __post_init__(self) -> None:
        """Check the request and byte identity without filesystem effects."""
        if not isinstance(self.source_root, Path):
            raise TypeError("source_root must be a Path")
        if (
            type(self.manifest_bytes) is not bytes
            or type(self.manifest_sha256) is not str
        ):
            raise TypeError("expected manifest bytes and a string digest")
        if len(self.manifest_bytes) > 4 * 1024**2:
            raise ValueError("manifest exceeds the byte limit")
        if hashlib.sha256(self.manifest_bytes).hexdigest() != self.manifest_sha256:
            raise ValueError("saved-state manifest identity mismatch")
        exact_positive_integer(self.point_index, "point_index")
        if self.point_index >= 2**31:
            raise ValueError("point_index must fit a signed int32")
        if type(self.coordinate_tolerance) is not ScalarQuantity:
            raise TypeError("coordinate tolerance must be a ScalarQuantity")
        if self.coordinate_tolerance.unit != _INVERSE_BOHR:
            raise ValueError("coordinate tolerance must be in 1/bohr")
        exact_nonnegative_float(
            self.coordinate_tolerance.magnitude, "coordinate tolerance"
        )

    def execute(self) -> _DecodedWavefunction:
        """Verify the selected manifest and decode a single immutable point.

        Returns
        -------
        _DecodedWavefunction
            Source bindings, native headers, ordered Miller triples, complex
            coefficients and coordinate comparisons. No column is normalized.

        Raises
        ------
        TypeError, ValueError
            A manifest, source, profile, layout or correlation check failed.
        OSError
            An artifact could not be read.
        FloatingPointError
            A coordinate conversion or subtraction overflowed or underflowed.
        """
        manifest = QeSavedStateManifestJsonCodec().loads(payload=self.manifest_bytes)
        if (
            manifest.calculation is not QeSavedStateCalculation.nscf
            or manifest.producer_version != "7.5"
        ):
            raise ValueError("expected a PWSCF 7.5 NSCF saved state")
        directory = f"{manifest.prefix}.save"
        artifacts = {item.relative_path: item for item in manifest.artifacts}
        xml = artifacts.get(f"{directory}/data-file-schema.xml")
        wave = artifacts.get(f"{directory}/wfc{self.point_index}.dat")
        if xml is None or xml.role is not QeSavedStateArtifactRole.qexsd:
            raise ValueError("missing declared QEXSD file")
        if wave is None or wave.role is not QeSavedStateArtifactRole.wavefunction:
            raise ValueError("missing declared wavefunction for this point")
        if xml.byte_size > 8 * 1024**2 or wave.byte_size > 18 * 1024**2:
            raise ValueError("point source exceeds the byte limit")
        paths = QeSavedStateManifestVerifier().verify(
            manifest=manifest, source_root=self.source_root
        )
        verified = dict(zip(manifest.artifacts, paths, strict=True))
        source = QexsdSource(
            canonical_path=verified[xml].absolute().as_posix(),
            sha256=xml.sha256,
            byte_count=xml.byte_size,
            content=self._read(path=verified[xml], artifact=xml),
        )
        document = QuantumEspressoXsdDocumentParser(source=source).execute()
        counts = self._point_counts(source=source, document=document, manifest=manifest)
        return self._decode(
            payload=self._read(path=verified[wave], artifact=wave),
            artifact=wave,
            document=document,
            counts=counts,
        )

    def _read(self, *, path: Path, artifact: QeSavedStateArtifact) -> bytes:
        """Recheck the actual bounded snapshot, not just a previously verified path."""
        if path.is_symlink() or not path.is_file():
            raise ValueError("expected a regular saved-state file")
        with path.open("rb") as stream:
            payload = stream.read(artifact.byte_size + 1)
        if (
            len(payload) != artifact.byte_size
            or hashlib.sha256(payload).hexdigest() != artifact.sha256
        ):
            raise ValueError("saved-state payload differs from verified identity")
        return payload

    def _point_counts(
        self,
        *,
        source: QexsdSource,
        document: QexsdDocument,
        manifest: QeSavedStateManifest,
    ) -> tuple[int, ...]:
        """Check the profile and extract missing point metadata from the same XML."""
        if (
            document.qexsd_version != "25.05.21"
            or document.producing_application != "PWSCF"
            or document.producing_application_version != "7.5"
            or document.declared_unit_system_label != "Hartree atomic units"
            or document.exit_status != 0
        ):
            raise ValueError("unsupported QEXSD wavefunction profile")
        if self.point_index > document.sampled_k_point_count:
            raise ValueError("point not present in QEXSD")
        expected = tuple(
            sorted((item.symbol, item.filename) for item in manifest.pseudopotentials)
        )
        if (
            tuple(sorted((name, filename) for name, _, filename in document.species))
            != expected
        ):
            raise ValueError("QEXSD species and saved-state pseudopotentials differ")
        root = ET.fromstring(source.content)
        calculations = root.findall("input/control_variables/calculation")
        if (
            len(calculations) != 1
            or len(calculations[0])
            or (calculations[0].text or "").strip() != "nscf"
        ):
            raise ValueError("expected a QEXSD NSCF calculation")
        # The document parser has already required a unique output/band_structure.
        bands = root.find("output/band_structure")
        if bands is None:
            raise ValueError("missing QEXSD band structure")
        for flag in ("lsda", "noncolin", "spinorbit"):
            flags = bands.findall(flag)
            if len(flags) != 1:
                raise ValueError(f"expected one explicit false QEXSD {flag} flag")
            for section in ("input/spin", "output/magnetization"):
                flags.extend(root.findall(f"{section}/{flag}"))
            if any(
                len(field) or (field.text or "").strip() != "false" for field in flags
            ):
                raise ValueError(f"incompatible QEXSD {flag} flag")
        counts: list[int] = []
        for entry in bands.findall("ks_energies"):
            fields = entry.findall("npw")
            if len(fields) != 1 or len(fields[0]):
                raise ValueError("expected one QEXSD npw per point")
            token = (fields[0].text or "").strip()
            if not re.fullmatch(r"[0-9]{1,10}", token) or not 1 <= int(token) < 2**31:
                raise ValueError("expected a positive int32 QEXSD npw")
            counts.append(int(token))
        return tuple(counts)

    def _residual(
        self, *, native: Float64Array, xml: Float64Array, scale: ScalarQuantity
    ) -> Float64Array:
        """Compare componentwise in inverse bohr without snapping either source."""
        with np.errstate(over="raise", invalid="raise", under="raise"):
            residual = native - scale.magnitude * xml
        if np.max(np.abs(residual)) > self.coordinate_tolerance.magnitude:
            raise ValueError("wavefunction coordinates disagree with QEXSD")
        return residual

    def _decode(
        self,
        *,
        payload: bytes,
        artifact: QeSavedStateArtifact,
        document: QexsdDocument,
        counts: tuple[int, ...],
    ) -> _DecodedWavefunction:
        """Consume full-complex sequential records, using igwx rather than ngw."""
        records = _WavefunctionRecords(payload=payload)
        point, x, y, z, spin, gamma, scalef = struct.unpack(
            "<i3diid", records.take(size=44)
        )
        ngw, rows, npol, bands = struct.unpack("<4i", records.take(size=16))
        if point != self.point_index:
            raise ValueError("wavefunction point number mismatch")
        if spin != 1 or gamma != 0 or scalef != 1.0 or npol != 1:
            raise ValueError("unsupported wavefunction spin, packing or scale")
        if (
            ngw <= 0
            or not 1 <= rows <= self._MAX_ROWS
            or not 1 <= bands <= self._MAX_BANDS
            or rows * bands > self._MAX_COEFFICIENTS
        ):
            raise ValueError("wavefunction dimensions outside profile limits")
        if rows != counts[point - 1] or bands != document.band_count:
            raise ValueError("wavefunction dimensions disagree with QEXSD")
        if len(payload) != 132 + 12 * rows + 16 * rows * bands + 8 * (4 + bands):
            raise ValueError("incorrect wavefunction byte count")
        k = VectorQuantity(
            magnitude=np.array([x, y, z], dtype=np.float64), unit=_INVERSE_BOHR
        )
        axes = MatrixQuantity(
            magnitude=np.frombuffer(records.take(size=72), dtype="<f8").reshape(3, 3).T,
            unit=_INVERSE_BOHR,
        )
        scale = ScalarQuantity(
            magnitude=math.tau / document.atomic_structure_alat, unit=_INVERSE_BOHR
        )
        delta = self._residual(
            native=k.magnitude,
            xml=np.asarray(document.k_points[point - 1], dtype=np.float64),
            scale=scale,
        )
        axes_delta = self._residual(
            native=axes.magnitude,
            xml=np.asarray(
                document.reciprocal_lattice_coefficients, dtype=np.float64
            ).T,
            scale=scale,
        )
        miller = (
            np.frombuffer(records.take(size=12 * rows), dtype="<i4")
            .reshape(rows, 3)
            .astype(np.int64)
        )
        if np.unique(miller, axis=0).shape[0] != rows:
            raise ValueError("duplicate Miller index")
        coefficients: Complex128Array = np.empty((rows, bands), dtype=np.complex128)
        for band in range(bands):
            column = np.frombuffer(records.take(size=16 * rows), dtype="<c16")
            if not np.any(column):
                raise ValueError("expected a nonzero wavefunction band")
            coefficients[:, band] = column
        return _DecodedWavefunction(
            manifest_sha256=self.manifest_sha256,
            artifact=artifact,
            document=document,
            point_index=point,
            plane_wave_counts=counts,
            ngw=ngw,
            igwx=rows,
            nbnd=bands,
            ispin=spin,
            gamma_only=bool(gamma),
            scalef=scalef,
            npol=npol,
            wavevector=k,
            reciprocal_vectors=axes,
            reciprocal_scale=scale,
            wavevector_residual=VectorQuantity(magnitude=delta, unit=_INVERSE_BOHR),
            reciprocal_residuals=MatrixQuantity(
                magnitude=axes_delta, unit=_INVERSE_BOHR
            ),
            coordinate_tolerance=self.coordinate_tolerance,
            miller_indices=immutable_int64_array(miller, "Miller indices"),
            coefficients=ComplexMatrixQuantity(magnitude=coefficients, unit=Unitless()),
        )
