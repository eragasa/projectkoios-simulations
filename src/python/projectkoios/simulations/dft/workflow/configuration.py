"""Base configuration identity for density-functional-theory workflows."""

from __future__ import annotations

from abc import ABC

from projectkoios.simulations.serialization import BaseTypedRecord


class DftWorkflowConfiguration(BaseTypedRecord, ABC):
    """Base typed-serialization boundary for one DFT workflow configuration."""

    __slots__ = ()


__all__ = ("DftWorkflowConfiguration",)
