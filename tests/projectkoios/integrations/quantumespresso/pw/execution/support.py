"""Exact executable bindings for controlled non-calculator test fixtures."""

from __future__ import annotations

import hashlib
from pathlib import Path

from projectkoios.simulations.execution import (
    CalculatorExecutableBinding,
    CalculatorExecutableIdentity,
)


def executable_binding(path: Path) -> CalculatorExecutableBinding:
    """Identify current controlled-fixture bytes without claiming a QE version."""
    resolved = path.resolve(strict=True)
    content = resolved.read_bytes()
    return CalculatorExecutableBinding(
        identity=CalculatorExecutableIdentity(
            calculator_name="controlled test executable",
            calculator_version="fixture-1",
            byte_size=len(content),
            sha256=hashlib.sha256(content).hexdigest(),
        ),
        path=resolved,
    )
