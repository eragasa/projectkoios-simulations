"""Contracts for ordinary string-mapped Enum vocabularies."""

from enum import Enum
from typing import cast

import pytest

from projectkoios.simulations.typing import StrWireEnum

pytestmark = pytest.mark.software_verification


class ExampleStrWireEnum(StrWireEnum):
    """Provide a local closed vocabulary for base-contract verification."""

    FIRST = "first"
    SECOND = "second"


class TestStrWireEnum:
    """Establish ordinary-Enum identity and explicit wire conversion."""

    def test_subclass__remains_an_ordinary_enum_not_a_string(self) -> None:
        assert issubclass(ExampleStrWireEnum, Enum)
        assert not issubclass(ExampleStrWireEnum, str)
        assert not isinstance(ExampleStrWireEnum.FIRST, str)

    def test_mapping__round_trips_exact_built_in_strings(self) -> None:
        for member in ExampleStrWireEnum:
            wire = member.to_wire()
            assert type(wire) is str
            assert ExampleStrWireEnum.from_wire(wire) is member

    def test_from_wire__rejects_wrong_or_unknown_strings(self) -> None:
        with pytest.raises(TypeError, match="built-in string"):
            ExampleStrWireEnum.from_wire(cast(str, True))
        with pytest.raises(ValueError, match="ExampleStrWireEnum"):
            ExampleStrWireEnum.from_wire("unknown")

    def test_subclass__rejects_non_string_member_values_at_definition(self) -> None:
        with pytest.raises(TypeError, match="member values"):

            class InvalidIntegerWireEnum(StrWireEnum):
                """Attempt to define an invalid non-string vocabulary."""

                VALUE = 1
