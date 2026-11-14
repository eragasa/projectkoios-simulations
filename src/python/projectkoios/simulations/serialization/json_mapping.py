"""Canonical JSON conversion for typed simulation-record mappings."""

from __future__ import annotations

import json
from collections.abc import Mapping

from projectkoios.simulations.serialization.values import SerializableValue

type JsonScalar = None | bool | int | float | str
type JsonValue = JsonScalar | list[JsonValue] | dict[str, JsonValue]


class TypedJsonMappingCodec:
    """Convert typed simulation mappings to and from canonical JSON bytes."""

    __slots__ = ()

    def serialize(self, values: Mapping[str, SerializableValue]) -> bytes:
        """Serialize one string-keyed typed mapping to canonical JSON bytes."""
        if not isinstance(values, Mapping):
            raise TypeError("values must be a mapping")
        normalized = self._normalize(values)
        if type(normalized) is not dict:
            raise TypeError("values must normalize to a JSON object")
        return (
            json.dumps(normalized, allow_nan=False, indent=2, sort_keys=True) + "\n"
        ).encode("utf-8")

    def deserialize(self, wire: bytes) -> Mapping[str, SerializableValue]:
        """Deserialize canonical JSON bytes to one typed mapping."""
        if type(wire) is not bytes:
            raise TypeError("wire must be built-in bytes")

        decoded: JsonValue = json.loads(
            wire.decode("utf-8"),
            object_pairs_hook=self._reject_duplicate_keys,
            parse_constant=self._reject_constant,
        )
        if type(decoded) is not dict:
            raise TypeError("JSON bytes must decode to a mapping")
        return {key: self._restore(item) for key, item in decoded.items()}

    def _reject_constant(self, value: str) -> JsonValue:
        raise ValueError(f"nonstandard JSON numeric constant is forbidden: {value}")

    def _reject_duplicate_keys(
        self,
        pairs: list[tuple[str, JsonValue]],
    ) -> dict[str, JsonValue]:
        result: dict[str, JsonValue] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON object key is forbidden: {key}")
            result[key] = value
        return result

    def _restore(self, value: JsonValue) -> SerializableValue:
        if isinstance(value, list):
            return [self._restore(item) for item in value]
        if isinstance(value, dict):
            return {key: self._restore(item) for key, item in value.items()}
        return value

    def _normalize(self, value: SerializableValue) -> JsonValue:
        if value is None:
            return None
        if type(value) is bool:
            return value
        if type(value) is int:
            return value
        if type(value) is float:
            return value
        if type(value) is str:
            return value
        if isinstance(value, tuple | list):
            return [self._normalize(item) for item in value]
        if isinstance(value, Mapping):
            result: dict[str, JsonValue] = {}
            for key, item in value.items():
                if type(key) is not str:
                    raise TypeError("mapping keys must be built-in strings")
                result[key] = self._normalize(item)
            return result
        raise TypeError(f"unsupported serializable value type: {type(value).__name__}")


__all__ = ("TypedJsonMappingCodec",)
