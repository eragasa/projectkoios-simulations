"""Closed metadata and ordered payload streams for synthetic QE observations."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from hashlib import sha256
from typing import Never

_PROFILE = "qe-uspp-observations/1"
_PARTS = ("A-factors", "B-factors", "C-actions", "A-actions", "B-actions")
_PRODUCERS = ("build_a", "build_b", "candidate", "build_a", "build_b")
_FACTOR_ROLES = (
    "mill",
    "igk",
    "global",
    "xk",
    "bg",
    "tau",
    "alat",
    "omega",
    "atoms",
    "vkb-axis",
    "qq-row",
    "qq-column",
    "vkb",
    "qq-1",
    "qq-2",
)
_PLAN_RECORDS = (
    "attempt",
    "occurrence",
    "saved_manifest",
    "source",
    "build_a",
    "build_b",
    "candidate",
    "reader",
    "normalization",
    "budgets",
    "resources",
)
type _Json = str | int | list[_Json] | dict[str, _Json]
type _Record = dict[str, _Json]
type _Key = tuple[str, str, int, int, str]
type _Stream = Iterable[tuple[_Key, bytes]]


def _integer(token: str) -> int:
    """Reject signs, including negative zero, and out-of-range JSON integers."""
    if token.startswith("-") or len(token) > 19 or int(token) >= 2**63:
        raise ValueError("invalid observation integer")
    return int(token)


def _reject(token: str) -> Never:
    """No floating metadata or nonstandard constants."""
    raise ValueError("invalid observation number")


def _unique(pairs: list[tuple[str, _Json]]) -> _Record:
    """Check keys after JSON escape decoding, including nested records."""
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("duplicate observation field")
    return values


def _digest(value: _Json) -> str:
    """Require the literal lowercase byte identity, not a locator."""
    if type(value) is not str or not re.fullmatch("[a-f0-9]{64}", value):
        raise ValueError("expected lowercase SHA-256")
    return value


def _verify(*, data: bytes, expected: str, size: int) -> None:
    """Verify the exact bounded immutable buffer being decoded."""
    if type(data) is not bytes:
        raise TypeError("expected immutable observation bytes")
    if len(data) != size or sha256(data).hexdigest() != _digest(expected):
        raise ValueError("observation length or digest differs")


def _closed(value: _Json, *fields: str) -> _Record:
    """Require exactly one complete object with the declared field set."""
    if type(value) is not dict or value.keys() != set(fields):
        raise ValueError("unexpected observation fields")
    return value


def _array(value: _Json, count: int) -> list[_Json]:
    """Validate a fixed-length JSON sequence before iteration."""
    if type(value) is not list or len(value) != count:
        raise ValueError("incomplete or extra inventory")
    return value


def _metadata(data: bytes, expected: str, *fields: str) -> _Record:
    """Bound size and nesting before JSON decoding, accounting for escaped quotes."""
    if type(data) is not bytes or len(data) > 2**20:
        raise ValueError("expected at most 1 MiB of metadata bytes")
    _verify(data=data, expected=expected, size=len(data))
    text = data.decode("utf-8")
    depth = 0
    quoted = escaped = False
    for c in text:
        if escaped:
            escaped = False
        elif quoted and c == "\\":
            escaped = True
        elif c == '"':
            quoted = not quoted
        elif not quoted:
            depth += int(c in "[{") - int(c in "]}")
            if not 0 <= depth <= 8:
                raise ValueError("observation metadata nesting")
    value: _Json = json.loads(
        text,
        object_pairs_hook=_unique,
        parse_int=_integer,
        parse_float=_reject,
        parse_constant=_reject,
    )

    # JSON bool is an int subclass; equality alone cannot enforce a count.
    def validate(node: _Json) -> None:
        if type(node) is dict:
            for child in node.values():
                validate(child)
        elif type(node) is list:
            for child in node:
                validate(child)
        elif type(node) not in (int, str):
            raise ValueError("unexpected observation scalar")

    validate(value)
    return _closed(value, *fields)


@dataclass(frozen=True, slots=True, kw_only=True)
class _Point:
    """Ordered point selection with independently committed synthetic inputs."""

    ik: int
    rows: int
    wavefunction: str
    coordinates: str
    probes: tuple[str, ...]

    @property
    def widths(self) -> tuple[int, ...]:
        """Expected call widths, including the short last tile and rotation."""
        return (
            20,
            1,
            2,
            1,
            *(min(16, self.rows - i) for i in range(0, self.rows, 16)),
            20,
        )

    def layout(self, *, part: str) -> Iterator[tuple[int, str, int]]:
        """Yield required block, role and byte count in transport order."""
        n = self.rows
        if part in _PARTS[:2]:
            sizes = (
                24 * n,
                8 * n,
                8 * n,
                24,
                72,
                48,
                8,
                8,
                48,
                864,
                864,
                864,
                576 * n,
                2592,
                2592,
            )
            for role, size in zip(_FACTOR_ROLES, sizes, strict=True):
                yield 0, role, size
            return
        roles = (
            ("input", "full")
            if part == "A-actions"
            else ("input", "full", "correction")
        )
        for index, width in enumerate(self.widths, 1):
            for role in roles:
                yield index, role, 16 * n * width


@dataclass(frozen=True, slots=True, kw_only=True)
class _Plan:
    """Authenticated plan identity and the bindings used by this synthetic profile."""

    digest: str
    attempt: str
    source: str
    producers: tuple[str, ...]
    points: tuple[_Point, ...]

    @classmethod
    def decode(cls, *, data: bytes, expected: str) -> _Plan:
        """Bind both selected points without accepting a relaxed profile."""
        rec = _metadata(data, expected, "profile", *_PLAN_RECORDS, "points")
        for key in _PLAN_RECORDS:
            _digest(rec[key])
        if (
            rec["profile"] != _PROFILE
            or rec["build_a"] == rec["build_b"]
            or rec["candidate"] == rec["reader"]
        ):
            raise ValueError("unexpected profile or indistinguishable producers")
        points = []
        for kind, item in zip(
            ("zero", "nonzero"), _array(rec["points"], 2), strict=True
        ):
            point = _closed(
                item, "ik", "kind", "rows", "wavefunction", "coordinates", "probes"
            )
            ik, n = point["ik"], point["rows"]
            if (
                type(ik) is not int
                or not 1 <= ik < 2**31
                or point["kind"] != kind
                or type(n) is not int
                or not 21 <= n <= 2048
            ):
                raise ValueError("invalid point selection")
            probes = tuple(map(_digest, _array(point["probes"], 5 + (n + 15) // 16)))
            if probes[1] != probes[3]:
                raise ValueError("inconsistent repeated probe")
            points.append(
                _Point(
                    ik=ik,
                    rows=n,
                    wavefunction=_digest(point["wavefunction"]),
                    coordinates=_digest(point["coordinates"]),
                    probes=probes,
                )
            )
        if points[0].ik == points[1].ik:
            raise ValueError("duplicate point selection")
        return cls(
            digest=expected,
            attempt=_digest(rec["attempt"]),
            source=_digest(rec["source"]),
            producers=tuple(_digest(rec[k]) for k in _PRODUCERS),
            points=tuple(points),
        )


@dataclass(frozen=True, slots=True)
class _Manifest:
    """Validated expected keys and sizes; no external iterators in retained data."""

    entries: tuple[tuple[_Key, int, str], ...]

    @classmethod
    def decode(
        cls,
        *,
        plan: _Plan,
        index: int,
        data: bytes,
        expected: str,
        parents: tuple[str, ...],
    ) -> _Manifest:
        """Check the entire keyed inventory, independent of the payload source."""
        rec = _metadata(
            data,
            expected,
            "profile",
            "plan",
            "attempt",
            "part",
            "producer",
            "parents",
            "entries",
        )
        part = _PARTS[index]
        entries = rec.pop("entries")
        if rec != {
            "profile": _PROFILE,
            "plan": plan.digest,
            "attempt": plan.attempt,
            "part": part,
            "producer": plan.producers[index],
            "parents": list(parents),
        }:
            raise ValueError("manifest association differs")
        layout = [
            (p.ik, b, r, s) for p in plan.points for b, r, s in p.layout(part=part)
        ]
        result: list[tuple[_Key, int, str]] = []
        for value, (ik, b, role, size) in zip(
            _array(entries, len(layout)), layout, strict=True
        ):
            entry = _closed(value, "ik", "block", "role", "byte_count", "sha256")
            if (entry["ik"], entry["block"], entry["role"], entry["byte_count"]) != (
                ik,
                b,
                role,
                size,
            ):
                raise ValueError("unexpected observation layout")
            result.append(
                ((plan.digest, part, ik, b, role), size, _digest(entry["sha256"]))
            )
        return cls(tuple(result))

    def read(self, *, stream: Iterator[tuple[_Key, bytes]]) -> Iterator[bytes]:
        """Check each key, exact byte count and digest, then require clean EOF."""
        for expected, size, digest in self.entries:
            try:
                item = next(stream)
            except StopIteration as exc:
                raise ValueError("incomplete payload stream") from exc
            if type(item) is not tuple or len(item) != 2:
                raise TypeError("expected keyed payload")
            key, data = item
            if (
                type(key) is not tuple
                or len(key) != 5
                or any(
                    type(a) is not type(b) for a, b in zip(key, expected, strict=True)
                )
                or key != expected
            ):
                raise ValueError("payload key differs")
            _verify(data=data, expected=digest, size=size)
            yield data
        _finish(stream)


def _finish(stream: Iterator[bytes] | Iterator[tuple[_Key, bytes]]) -> None:
    """Force trailing validation and propagate source faults after the last item."""
    try:
        next(stream)
    except StopIteration:
        return
    raise ValueError("extra observation payload")
