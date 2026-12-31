"""Independent synthetic wire fixture for the importer and observation reader.

No production serializers, native states or candidate actions supply the
expected values. Rebuild invented identities after a deliberate mutation to
exercise semantic checks rather than merely the first digest comparison.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from struct import pack

import numpy as np

from projectkoios.numerics.numpy.typing import Complex128Array

type Payload = tuple[tuple[str, str, int, int, str], bytes]
type Change = Callable[[str, int, int, str, bytes], bytes]
PARTS = ("A-factors", "B-factors", "C-actions", "A-actions", "B-actions")


def digest(data: bytes, /) -> str:
    """Hash the original bytes, not a reserialization."""
    return sha256(data).hexdigest()


def _complex(values: Complex128Array, /) -> bytes:
    """Write columns as explicit binary64 pairs, preserving signed zero."""
    return b"".join(
        pack("<dd", float(z.real), float(z.imag)) for column in values.T for z in column
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class SyntheticAttempt:
    """Detached fixture bytes; callers choose which parts are visible to C."""

    plan: bytes
    source: bytes
    saved: tuple[bytes, bytes]
    seal: bytes
    receipt: bytes
    manifests: tuple[bytes, ...]
    streams: tuple[tuple[Payload, ...], ...]


def probes_for_rows(*, n: int) -> tuple[Complex128Array, ...]:
    """The saved S-orthonormal frame is disjoint from both bright probes."""
    identity = np.eye(n, dtype=np.complex128)
    frame = identity[:, 2:22] / 2
    first = identity[:, :1]
    pair = identity[:, :2].copy()
    pair.imag[-1, 0], pair.imag[-2, 1] = 1, -1
    rotated = frame.copy()
    rotated.real[:, :2] = frame.imag[:, [1, 0]] * [-1, 1]
    rotated.imag[:, :2] = frame.real[:, [1, 0]] * [1, -1]
    return (
        frame,
        first,
        pair,
        first,
        *np.split(identity, range(16, n, 16), axis=1),
        rotated,
    )


def _correction(x: Complex128Array, /) -> Complex128Array:
    """Evaluate the analytic two-site row formula, not a beta contraction."""
    result = np.zeros_like(x)
    result[2:22] = 3 * x[2:22]
    result[0] = (x[0] - 1j * x[-1]) / 2
    result[-1] = 1j * result[0]
    result[1] = x[1] + 1j * x[-2]
    result[-2] = -1j * result[1]
    return result


def synthetic_attempt(*, change: Change | None = None) -> SyntheticAttempt:
    """Build 24/33-row controls with a four-cycle, gapped ranks and type order 2,1.

    Parameters
    ----------
    change
        Optional replacement of synthetic bytes before the manifests are
        bound. Expected saved-order site hashes remain independent.
    """
    profile = "qe-uspp-observations/1"

    def fake(label: str) -> str:
        """Give each invented external record a distinct fixture identity."""
        return digest(("invented:" + label).encode())

    def encode(
        value: dict[
            str,
            str
            | int
            | list[str]
            | list[int]
            | list[list[int]]
            | list[dict[str, int | str | list[str]]],
        ],
    ) -> bytes:
        """Serialize only this fixture's finite JSON vocabulary."""
        return json.dumps(value, separators=(",", ":")).encode()

    axes = [
        (1, 0, 1),
        (2, 0, 1),
        (3, 1, 2),
        (3, 1, 3),
        (3, 1, 4),
        (4, 1, 2),
        (4, 1, 3),
        (4, 1, 4),
        *((p, 2, m) for p in (5, 6) for m in range(5, 10)),
    ]
    axis = b"".join(pack("<qqq", *triple) for triple in axes) * 2
    payloads: dict[str, list[tuple[int, int, str, bytes]]] = {p: [] for p in PARTS}
    points: list[dict[str, int | str | list[str]]] = []
    traces: list[dict[str, int | str | list[str]]] = []
    sites: list[dict[str, int | str | list[str]]] = []
    saved = []
    for ik, n in ((7, 24), (3, 33)):
        probes = probes_for_rows(n=n)
        order = [3, 0, 1, 2, *range(4, n)]
        labels = [pack("<qqq", i, 0, -i) for i in range(n)]
        saved.append(b"".join(labels) + _complex(probes[0]))
        # The second source atom is packed first. Within each atom ten
        # frame channels precede eight identical end-supported columns.
        beta = np.zeros((n, 36), dtype=np.complex128)
        augmentation = []
        for a, offset in enumerate((18, 0)):
            beta[2 + 10 * a : 12 + 10 * a, offset : offset + 10] = np.eye(10)
            beta[a, offset + 10 : offset + 18] = 1
            beta[-1 - a, offset + 10 : offset + 18] = (1 - 2 * a) * 1j
            q = np.diag([3.0] * 10 + [(a + 1) / 16] * 8)
            augmentation.append(q.astype("<f8").tobytes(order="F"))
            sites.append(
                dict(
                    ik=ik,
                    atom=a + 1,
                    projectors=digest(_complex(beta[:, offset : offset + 18])),
                    augmentation=digest(augmentation[-1]),
                )
            )
        factors = {
            "mill": b"".join(labels[i] for i in order),
            "igk": b"".join(pack("<q", 101 + i) for i in order),
            "global": b"".join(pack("<q", 10 * (i + 1)) for i in order),
            "xk": pack("<3d", 0 if ik == 7 else 0.25, 0, 0),
            "bg": pack("<9d", 1, 0, 0, 0, 1, 0, 0, 0, 1),
            "tau": pack("<6d", 0, 0, 0, 0.5, 0, 0),
            "alat": pack("<d", 2),
            "omega": pack("<d", 8),
            "atoms": pack("<6q", 2, 18, 18, 1, 18, 0),
            "vkb-axis": axis,
            "qq-row": axis,
            "qq-column": axis,
            "vkb": _complex(beta[order]),
            "qq-1": augmentation[0],
            "qq-2": augmentation[1],
        }
        for part in PARTS[:2]:
            for role, data in factors.items():
                raw = change(part, ik, 0, role, data) if change else data
                payloads[part].append((ik, 0, role, raw))
        committed = {r: v for i, _, r, v in payloads["A-factors"] if i == ik}
        traces.append(
            dict(
                ik=ik,
                indices=digest(
                    committed["mill"] + committed["igk"] + committed["global"]
                ),
            )
        )
        geometry = b"".join(committed[k] for k in ("xk", "bg", "tau", "alat", "omega"))
        points.append(
            dict(
                ik=ik,
                kind="zero" if ik == 7 else "nonzero",
                rows=n,
                wavefunction=digest(saved[-1]),
                coordinates=digest(geometry),
                probes=[digest(_complex(x)) for x in probes],
            )
        )
        for j, x in enumerate(probes, 1):
            correction = _correction(x)
            for part in PARTS[2:]:
                for role, y in (
                    ("input", x),
                    ("full", x + correction),
                    ("correction", correction),
                ):
                    if part == "A-actions" and role == "correction":
                        continue
                    raw = _complex(y if part == "C-actions" else y[order])
                    payloads[part].append(
                        (ik, j, role, change(part, ik, j, role, raw) if change else raw)
                    )
    radial = [0, 0, 1, 1, 2, 2]
    source = encode(
        dict(
            profile="synthetic-uspp-source/1",
            types=[2, 1],
            radial=[radial, radial],
            points=traces,
        )
    )
    plan = encode(
        dict(
            profile=profile,
            source=digest(source),
            points=points,
            **{
                k: fake(k)
                for k in (
                    "attempt",
                    "occurrence",
                    "saved_manifest",
                    "build_a",
                    "build_b",
                    "candidate",
                    "reader",
                    "normalization",
                    "budgets",
                    "resources",
                )
            },
        )
    )
    manifests = []
    streams = []
    hashes: dict[str, str] = {}
    for part, actor, parent in zip(
        PARTS,
        ("build_a", "build_b", "candidate", "build_a", "build_b"),
        ("", "", "A-factors", "A-factors", "B-factors"),
        strict=True,
    ):
        entries: list[dict[str, int | str | list[str]]] = [
            dict(ik=i, block=b, role=r, byte_count=len(data), sha256=digest(data))
            for i, b, r, data in payloads[part]
        ]
        manifest = encode(
            dict(
                profile=profile,
                plan=digest(plan),
                attempt=fake("attempt"),
                part=part,
                producer=fake(actor),
                parents=[hashes[parent]] if parent else [],
                entries=entries,
            )
        )
        manifests.append(manifest)
        hashes[part] = digest(manifest)
        streams.append(
            tuple(
                ((digest(plan), part, i, b, r), data)
                for i, b, r, data in payloads[part]
            )
        )
    seal = encode(
        dict(
            profile=profile,
            plan=digest(plan),
            attempt=fake("attempt"),
            candidate=fake("candidate"),
            a_factors=hashes["A-factors"],
            c_actions=hashes["C-actions"],
            sites=sites,
        )
    )
    receipt = encode(
        dict(
            profile="synthetic-uspp-receipt/1",
            plan=digest(plan),
            attempt=fake("attempt"),
            supervisor=fake("supervisor"),
            seal=digest(seal),
            sealed=31,
            released=32,
            **hashes,
        )
    )
    return SyntheticAttempt(
        plan=plan,
        source=source,
        saved=(saved[0], saved[1]),
        seal=seal,
        receipt=receipt,
        manifests=tuple(manifests),
        streams=tuple(streams),
    )
