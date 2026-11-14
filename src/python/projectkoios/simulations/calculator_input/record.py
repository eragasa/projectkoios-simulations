"""Immutable exact prepared calculator-input records."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input.artifact import (
    CalculatorExternalInputRequirement,
    CalculatorInputArtifact,
)

_SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class CalculatorInputSourceReference:
    """Identify the exact simulation specification translated into inputs."""

    simulation_id: str
    representation: str
    schema_version: int
    byte_size: int
    sha256: str

    def __post_init__(self) -> None:
        for label, value in (
            ("simulation_id", self.simulation_id),
            ("representation", self.representation),
        ):
            if type(value) is not str or not value or value != value.strip():
                raise ValueError(f"{label} must be nonempty and stripped")
        if type(self.schema_version) is not int or self.schema_version <= 0:
            raise ValueError("schema_version must be a positive integer")
        if type(self.byte_size) is not int or self.byte_size <= 0:
            raise ValueError("byte_size must be a positive integer")
        if type(self.sha256) is not str or not _SHA256.fullmatch(self.sha256):
            raise ValueError("SHA-256 must be lowercase hexadecimal")


@dataclass(frozen=True, slots=True)
class CalculatorInputRecord:
    """Retain exact rendered inputs without granting calculator authority."""

    input_id: str
    schema_version: int
    source: CalculatorInputSourceReference
    integration_id: CalculatorIntegrationEnum
    calculator_name: str
    calculator_version_constraint: str
    representation: str
    artifacts: tuple[CalculatorInputArtifact, ...]
    external_requirements: tuple[CalculatorExternalInputRequirement, ...]
    preparation_operation: str
    preparation_version: str

    def __post_init__(self) -> None:
        for label, value in (
            ("input_id", self.input_id),
            ("calculator_name", self.calculator_name),
            ("calculator_version_constraint", self.calculator_version_constraint),
            ("representation", self.representation),
            ("preparation_operation", self.preparation_operation),
            ("preparation_version", self.preparation_version),
        ):
            if type(value) is not str or not value or value != value.strip():
                raise ValueError(f"{label} must be nonempty and stripped")
        if type(self.schema_version) is not int or self.schema_version <= 0:
            raise ValueError("schema_version must be a positive integer")
        if type(self.source) is not CalculatorInputSourceReference:
            raise TypeError("source must be a CalculatorInputSourceReference")
        if type(self.integration_id) is not CalculatorIntegrationEnum:
            raise TypeError("integration_id must be a CalculatorIntegrationEnum")
        if type(self.artifacts) is not tuple or not self.artifacts:
            raise ValueError("artifacts must be a nonempty tuple")
        if any(type(value) is not CalculatorInputArtifact for value in self.artifacts):
            raise TypeError("artifacts must contain CalculatorInputArtifact values")
        if len({value.filename for value in self.artifacts}) != len(self.artifacts):
            raise ValueError("calculator input artifact filenames must be unique")
        if len({value.role for value in self.artifacts}) != len(self.artifacts):
            raise ValueError("calculator input artifact roles must be unique")
        if type(self.external_requirements) is not tuple or any(
            type(value) is not CalculatorExternalInputRequirement
            for value in self.external_requirements
        ):
            raise TypeError(
                "external_requirements must contain "
                "CalculatorExternalInputRequirement values"
            )
        external_identities = tuple(
            (value.role, value.stable_id) for value in self.external_requirements
        )
        if len(external_identities) != len(set(external_identities)):
            raise ValueError("external input requirement identities must be unique")
        external_filenames = tuple(
            value.filename for value in self.external_requirements
        )
        if len(external_filenames) != len(set(external_filenames)):
            raise ValueError("external input requirement filenames must be unique")
        artifact_filenames = {value.filename for value in self.artifacts}
        if artifact_filenames.intersection(external_filenames):
            raise ValueError(
                "calculator input artifacts and external requirements must use "
                "distinct filenames"
            )

    @property
    def canonical_bytes(self) -> bytes:
        """Return the versioned canonical JSON identity of this input record."""
        payload = {
            "artifacts": [
                {
                    "byte_size": artifact.byte_size,
                    "filename": artifact.filename,
                    "media_type": artifact.media_type,
                    "role": artifact.role,
                    "sha256": artifact.sha256,
                }
                for artifact in self.artifacts
            ],
            "calculator_name": self.calculator_name,
            "calculator_version_constraint": self.calculator_version_constraint,
            "external_requirements": [
                {
                    "byte_size": requirement.byte_size,
                    "filename": requirement.filename,
                    "element_symbol": requirement.element_symbol,
                    "format": requirement.format,
                    "provenance": requirement.provenance,
                    "role": requirement.role,
                    "sha256": requirement.sha256,
                    "stable_id": requirement.stable_id,
                }
                for requirement in self.external_requirements
            ],
            "input_id": self.input_id,
            "integration_id": self.integration_id.to_wire(),
            "preparation_operation": self.preparation_operation,
            "preparation_version": self.preparation_version,
            "representation": self.representation,
            "schema_version": self.schema_version,
            "source": {
                "byte_size": self.source.byte_size,
                "representation": self.source.representation,
                "schema_version": self.source.schema_version,
                "sha256": self.source.sha256,
                "simulation_id": self.source.simulation_id,
            },
        }
        return (
            json.dumps(
                payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True
            )
            + "\n"
        ).encode("utf-8")

    @property
    def byte_size(self) -> int:
        """Return the canonical record byte size."""
        return len(self.canonical_bytes)

    @property
    def sha256(self) -> str:
        """Return the canonical record SHA-256."""
        return hashlib.sha256(self.canonical_bytes).hexdigest()
