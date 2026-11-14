"""Base configuration identity for plane-wave DFT workflows."""

from __future__ import annotations

from abc import ABC

from projectkoios.simulations.dft.workflow.configuration import (
    DftWorkflowConfiguration,
)


class PwDftWorkflowConfiguration(DftWorkflowConfiguration, ABC):
    """Base typed configuration for calculator-neutral plane-wave DFT workflows."""

    __slots__ = ()


__all__ = ("PwDftWorkflowConfiguration",)
