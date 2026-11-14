"""Explicit typed-mapping and canonical-JSON boundaries for simulation records."""

from projectkoios.simulations.serialization.records import BaseTypedRecord
from projectkoios.simulations.serialization.values import SerializableValue
from projectkoios.simulations.typing import StrWireEnum

__all__ = ("BaseTypedRecord", "SerializableValue", "StrWireEnum")
