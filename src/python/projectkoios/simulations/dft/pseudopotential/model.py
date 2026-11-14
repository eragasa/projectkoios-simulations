"""Plane-wave DFT pseudopotential parameterization and artifact identities."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.serialization import BaseTypedRecord, SerializableValue
from projectkoios.simulations.typing import StrWireEnum

_ELEMENT_SYMBOL = re.compile(r"[A-Z][a-z]?")
_SHA256 = re.compile(r"[0-9a-f]{64}")


class RelativisticTreatmentEnum(StrWireEnum):
    """Identify the relativistic treatment used to construct a pseudopotential."""

    SCALAR = "scalar-relativistic"
    FULL = "fully-relativistic"


@dataclass(frozen=True, slots=True)
class DftPwPseudopotential(BaseTypedRecord):
    """Bind one plane-wave DFT parameterization to exact artifact identity."""

    symbol: str
    exchange_correlation: str
    formalism: str
    relativistic_treatment: str
    valence_electrons: int
    calculator: CalculatorIntegrationEnum
    filename: str
    sha256: str
    byte_size: int

    def __post_init__(self) -> None:
        if type(self.symbol) is not str:
            raise TypeError("pseudopotential symbol must be a string")
        if not _ELEMENT_SYMBOL.fullmatch(self.symbol):
            raise ValueError("pseudopotential symbol must be an element symbol")
        for label, value in (
            ("exchange_correlation", self.exchange_correlation),
            ("formalism", self.formalism),
            ("relativistic_treatment", self.relativistic_treatment),
        ):
            if type(value) is not str:
                raise TypeError(f"{label} must be a string")
            if not value or value != value.strip():
                raise ValueError(f"{label} must be nonempty and stripped")
        if type(self.valence_electrons) is not int:
            raise TypeError("valence_electrons must be an integer")
        if self.valence_electrons <= 0:
            raise ValueError("valence_electrons must be positive")
        if type(self.calculator) is not CalculatorIntegrationEnum:
            raise TypeError("calculator must be a CalculatorIntegrationEnum")
        if (
            type(self.filename) is not str
            or not self.filename
            or self.filename in {".", ".."}
            or "/" in self.filename
            or "\\" in self.filename
        ):
            raise ValueError("pseudopotential filename must be a basename")
        if type(self.sha256) is not str or not _SHA256.fullmatch(self.sha256):
            raise ValueError("pseudopotential SHA-256 must be lowercase hexadecimal")
        if type(self.byte_size) is not int:
            raise TypeError("pseudopotential byte_size must be an integer")
        if self.byte_size <= 0:
            raise ValueError("pseudopotential byte_size must be positive")

    def verify_path(self, path: Path) -> None:
        """Verify one local deployment path against the exact artifact identity."""
        if not isinstance(path, Path):
            raise TypeError("pseudopotential path must be a Path")
        if not path.is_absolute() or ".." in path.parts:
            raise ValueError(
                "pseudopotential path must be absolute without parent traversal"
            )
        if path.name != self.filename:
            raise ValueError("pseudopotential path basename must match filename")
        resolved_path = path.resolve(strict=True)
        if not resolved_path.is_file():
            raise ValueError("pseudopotential path must resolve to a regular file")
        if resolved_path.stat().st_size != self.byte_size:
            raise ValueError("pseudopotential path byte size must match byte_size")
        if _sha256(resolved_path) != self.sha256:
            raise ValueError("pseudopotential path SHA-256 must match sha256")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "byte_size": self.byte_size,
            "calculator": self.calculator.to_wire(),
            "filename": self.filename,
            "pseudopotential": {
                "exchange_correlation": self.exchange_correlation,
                "formalism": self.formalism,
                "relativistic_treatment": self.relativistic_treatment,
                "symbol": self.symbol,
                "valence_electrons": self.valence_electrons,
            },
            "sha256": self.sha256,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        if set(values) != {
            "byte_size",
            "calculator",
            "filename",
            "pseudopotential",
            "sha256",
        }:
            raise ValueError("DFT-PW pseudopotential record fields do not match")
        pseudopotential = values["pseudopotential"]
        calculator = values["calculator"]
        filename = values["filename"]
        sha256 = values["sha256"]
        byte_size = values["byte_size"]
        if not isinstance(pseudopotential, Mapping):
            raise TypeError("pseudopotential must be a mapping")
        if set(pseudopotential) != {
            "exchange_correlation",
            "formalism",
            "relativistic_treatment",
            "symbol",
            "valence_electrons",
        }:
            raise ValueError("pseudopotential parameterization fields do not match")
        symbol = pseudopotential["symbol"]
        exchange_correlation = pseudopotential["exchange_correlation"]
        formalism = pseudopotential["formalism"]
        relativistic_treatment = pseudopotential["relativistic_treatment"]
        valence_electrons = pseudopotential["valence_electrons"]
        if type(symbol) is not str:
            raise TypeError("symbol must be a built-in string")
        if type(exchange_correlation) is not str:
            raise TypeError("exchange_correlation must be a built-in string")
        if type(formalism) is not str:
            raise TypeError("formalism must be a built-in string")
        if type(relativistic_treatment) is not str:
            raise TypeError("relativistic_treatment must be a built-in string")
        if type(valence_electrons) is not int:
            raise TypeError("valence_electrons must be a built-in integer")
        if type(calculator) is not str:
            raise TypeError("calculator must be a built-in string")
        if type(filename) is not str:
            raise TypeError("filename must be a built-in string")
        if type(sha256) is not str:
            raise TypeError("sha256 must be a built-in string")
        if type(byte_size) is not int:
            raise TypeError("byte_size must be a built-in integer")
        return cls(
            symbol=symbol,
            exchange_correlation=exchange_correlation,
            formalism=formalism,
            relativistic_treatment=relativistic_treatment,
            valence_electrons=valence_electrons,
            calculator=CalculatorIntegrationEnum.from_wire(calculator),
            filename=filename,
            sha256=sha256,
            byte_size=byte_size,
        )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
