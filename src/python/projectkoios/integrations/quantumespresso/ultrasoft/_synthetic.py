"""Point and channel association for invented inputs, never a QE restart reader."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from fractions import Fraction
from struct import iter_unpack, unpack

import numpy as np

from projectkoios.numerics.numpy.typing import Complex128Array, Int64Array
from projectkoios.physkit.units import ComplexMatrixQuantity, Unitless

from ._transport import (
    _FACTOR_ROLES,
    _array,
    _closed,
    _digest,
    _metadata,
    _Plan,
    _Point,
    _verify,
)
from .overlap import QeUltrasoftBasis, QeUltrasoftSiteFactors


def _quantity(values: Complex128Array, /) -> ComplexMatrixQuantity:
    """Detach finite complex coefficients in the synthetic unitless convention."""
    return ComplexMatrixQuantity(magnitude=values, unit=Unitless())


def _real_site(data: bytes, /) -> ComplexMatrixQuantity:
    """Embed both full axes of real qq_at, preserving even negative real zero."""
    q = np.zeros((18, 18), dtype=np.complex128)
    q.real = np.frombuffer(data, dtype="<f8").reshape(18, 18, order="F")
    if q.real.astype("<f8").tobytes(order="F") != data:
        raise ValueError("lossy site transfer")
    return _quantity(q)


@dataclass(frozen=True, slots=True, kw_only=True)
class _SyntheticTrace:
    """Expected species, radial order and per-point index traces from the plan."""

    types: tuple[int, ...]
    radial: tuple[tuple[int, ...], ...]
    indices: tuple[str, ...]

    @classmethod
    def decode(cls, *, data: bytes, plan: _Plan) -> _SyntheticTrace:
        """Require the synthetic record tag; no opaque native source is accepted."""
        rec = _metadata(data, plan.source, "profile", "types", "radial", "points")
        types = _array(rec["types"], 2)
        if rec["profile"] != "synthetic-uspp-source/1" or types not in (
            [1, 1],
            [1, 2],
            [2, 1],
        ):
            raise ValueError("expected synthetic species trace")
        species = tuple(int(t) for t in types if type(t) is int)
        radial = []
        for raw in _array(rec["radial"], max(species)):
            if type(raw) is not list or not 1 <= len(raw) <= 18:
                raise ValueError("invalid radial inventory")
            momenta = tuple(value for value in raw if type(value) is int)
            if (
                len(momenta) != len(raw)
                or sum(2 * l_value + 1 for l_value in momenta) != 18
            ):
                raise ValueError("expected 18 expanded channels per atom")
            radial.append(momenta)
        indices = []
        for point, raw_point in zip(plan.points, _array(rec["points"], 2), strict=True):
            entry = _closed(raw_point, "ik", "indices")
            if entry["ik"] != point.ik:
                raise ValueError("trace point order differs")
            indices.append(_digest(entry["indices"]))
        return cls(types=species, radial=tuple(radial), indices=tuple(indices))

    def atoms(self, *, payload: dict[str, bytes]) -> tuple[_Atom, ...]:
        """Resolve offsets and each axis separately from the radial inventory."""
        order = sorted(range(2), key=self.types.__getitem__)
        offsets = tuple(18 * order.index(a) for a in range(2))
        atoms = tuple(iter_unpack("<3q", payload["atoms"]))
        expected = tuple(
            (species, 18, offset)
            for species, offset in zip(self.types, offsets, strict=True)
        )
        if atoms != expected:
            raise ValueError("atom or projector offset differs")
        return tuple(
            _Atom.resolve(
                offset=offset, index=i, radial=self.radial[species - 1], payload=payload
            )
            for i, (offset, species) in enumerate(zip(offsets, self.types, strict=True))
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class _Atom:
    """Validated source-atom slice and independently decoded local ordinals."""

    offset: int
    projectors: tuple[int, ...]
    augmentation: tuple[int, ...]

    @classmethod
    def resolve(
        cls,
        *,
        offset: int,
        index: int,
        radial: tuple[int, ...],
        payload: dict[str, bytes],
    ) -> _Atom:
        labels = [
            (p, angular, angular**2 + m)
            for p, angular in enumerate(radial, 1)
            for m in range(1, 2 * angular + 2)
        ]
        ordinals = {label: i for i, label in enumerate(labels, 1)}

        def channels(axis: str) -> tuple[int, ...]:
            data = payload[axis][432 * index : 432 * (index + 1)]
            ids = tuple(ordinals.get(label, 0) for label in iter_unpack("<3q", data))
            if ids != tuple(range(1, 19)):
                raise ValueError(f"{axis} channel association differs")
            return ids

        columns = channels("vkb-axis")
        rows = channels("qq-row")
        channels("qq-column")
        return cls(offset=offset, projectors=columns, augmentation=rows)


def _coordinates(
    *, point: _Point, position: int, payload: dict[str, bytes], labels: Int64Array
) -> bytes:
    """Check exact synthetic geometry bytes and noninteger site contrast in turns."""
    cell = b"".join(payload[k] for k in ("bg", "tau", "alat", "omega"))
    data = payload["xk"] + cell
    _verify(data=data, expected=point.coordinates, size=160)
    if not np.isfinite(np.frombuffer(data, dtype="<f8")).all():
        raise ValueError("nonfinite synthetic coordinates")
    values = tuple(map(Fraction, unpack("<20d", data)))
    if min(values[-2:]) <= 0 or bool(any(values[:3])) != bool(position):
        raise ValueError("invalid cell scale or point kind")
    if position:
        delta = tuple(values[12 + i] - values[15 + i] for i in range(3))
        origin = sum((values[i] * delta[i] for i in range(3)), Fraction(0))
        columns = tuple(
            sum((values[3 + 3 * j + i] * delta[i] for i in range(3)), Fraction(0))
            for j in range(3)
        )
        for row in labels:
            turns = origin + sum(
                (int(row[j]) * columns[j] for j in range(3)), Fraction(0)
            )
            if turns.denominator != 1:
                break
        else:
            raise ValueError("no noninteger site contrast")
    return cell


@dataclass(frozen=True, slots=True, kw_only=True)
class _FactorBlock:
    """The verified transport buffers for one point; no inferred native units."""

    basis: QeUltrasoftBasis
    global_bytes: bytes
    atoms: tuple[_Atom, ...]
    projectors: bytes
    augmentation: tuple[bytes, bytes]
    cell: bytes

    @classmethod
    def read(
        cls,
        *,
        plan: _Plan,
        trace: _SyntheticTrace,
        position: int,
        stream: Iterator[bytes],
    ) -> _FactorBlock:
        """Check native rows, geometry, channel axes and atom offsets."""
        point = plan.points[position]
        raw = {role: next(stream) for role in _FACTOR_ROLES}
        indices = raw["mill"] + raw["igk"] + raw["global"]
        _verify(data=indices, expected=trace.indices[position], size=40 * point.rows)
        for role in ("igk", "global"):
            vector = np.frombuffer(raw[role], dtype="<i8")
            if min(vector) <= 0 or len(set(vector.tolist())) != point.rows:
                raise ValueError(f"invalid {role} indices")
        labels = (
            np.frombuffer(raw["mill"], dtype="<i8")
            .reshape(point.rows, 3)
            .astype(np.int64, copy=False)
        )
        basis = QeUltrasoftBasis(
            source_id=plan.digest, point_index=point.ik, miller_indices=labels
        )
        return cls(
            basis=basis,
            global_bytes=raw["global"],
            atoms=trace.atoms(payload=raw),
            projectors=raw["vkb"],
            augmentation=(raw["qq-1"], raw["qq-2"]),
            cell=_coordinates(
                point=point, position=position, payload=raw, labels=labels
            ),
        )

    def sites(
        self, *, basis: QeUltrasoftBasis, beta: Complex128Array
    ) -> tuple[QeUltrasoftSiteFactors, ...]:
        """Slice the validated global axis by source atom, not by species position."""
        return tuple(
            QeUltrasoftSiteFactors(
                basis=basis,
                atom_index=a,
                projectors=_quantity(beta[:, atom.offset : atom.offset + 18]),
                augmentation=_real_site(q),
                projector_channels=atom.projectors,
                augmentation_channels=atom.augmentation,
            )
            for a, (atom, q) in enumerate(
                zip(self.atoms, self.augmentation, strict=True), 1
            )
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class _SyntheticInputs:
    """Common plan and invented immutable saved buffers; never file paths."""

    plan: bytes = field(repr=False)
    plan_sha256: str
    source: bytes = field(repr=False)
    saved_points: tuple[bytes, bytes] = field(repr=False)
    _plan: _Plan = field(init=False, repr=False)
    _trace: _SyntheticTrace = field(init=False, repr=False)

    def __post_init__(self) -> None:
        """Validate the two distinct point identities before any stream access."""
        plan = _Plan.decode(data=self.plan, expected=self.plan_sha256)
        trace = _SyntheticTrace.decode(data=self.source, plan=plan)
        if type(self.saved_points) is not tuple or len(self.saved_points) != 2:
            raise TypeError("expected two immutable synthetic points")
        for data, point in zip(self.saved_points, plan.points, strict=True):
            _verify(data=data, expected=point.wavefunction, size=344 * point.rows)
            _verify(
                data=data[24 * point.rows :],
                expected=point.probes[0],
                size=320 * point.rows,
            )

        object.__setattr__(self, "_plan", plan)
        object.__setattr__(self, "_trace", trace)
