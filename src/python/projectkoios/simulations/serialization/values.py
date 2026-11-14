"""Closed JSON-compatible value inventory for simulation record mappings."""

from collections.abc import Mapping

type SerializableScalar = None | bool | int | float | str
type SerializableValue = (
    SerializableScalar
    | list[SerializableValue]
    | tuple[SerializableValue, ...]
    | Mapping[str, SerializableValue]
)

__all__ = ("SerializableValue",)
