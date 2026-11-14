"""Final typed-mapping and canonical-JSON boundaries for immutable records."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Self, final

from projectkoios.simulations.serialization.json_mapping import TypedJsonMappingCodec
from projectkoios.simulations.serialization.values import SerializableValue


class BaseTypedRecord(ABC):
    """Enforce final dictionary and JSON boundaries for one typed record."""

    __slots__ = ()

    @abstractmethod
    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the concrete record's nested typed mapping."""

    @classmethod
    @abstractmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct the concrete record from its typed mapping."""

    @final
    def to_dict(self) -> Mapping[str, SerializableValue]:
        """Return the concrete record as a typed mapping."""
        return self._mapping()

    @classmethod
    @final
    def from_dict(cls, values: Mapping[str, SerializableValue]) -> Self:
        """Reconstruct a concrete record from a typed mapping."""
        if not isinstance(values, Mapping):
            raise TypeError("values must be a mapping")
        return cls._from_mapping(values)

    @final
    def to_json(self) -> bytes:
        """Serialize the record to canonical UTF-8 JSON bytes."""
        return TypedJsonMappingCodec().serialize(self.to_dict())

    @classmethod
    @final
    def from_json(cls, wire: bytes) -> Self:
        """Deserialize canonical JSON bytes and validate the concrete record."""
        return cls.from_dict(TypedJsonMappingCodec().deserialize(wire))


__all__ = ("BaseTypedRecord",)
