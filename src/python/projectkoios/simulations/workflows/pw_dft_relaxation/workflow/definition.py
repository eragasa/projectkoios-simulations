"""Engine-neutral CPN topology for relaxation application composition."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PwDftRelaxationWorkflowDefinition:
    """Name application places and transitions without implementing a kernel."""

    name: str
    places: tuple[str, ...]
    transitions: tuple[str, ...]


def pw_dft_relaxation_workflow_definition() -> PwDftRelaxationWorkflowDefinition:
    """Return the fixed preparation and external-authority handoff lifecycle."""
    return PwDftRelaxationWorkflowDefinition(
        name="pw_dft_relaxation",
        places=(
            "campaign",
            "preparation_action",
            "input_prepared",
            "external_authority_required",
            "terminal_outcome",
        ),
        transitions=(
            "start_preparation",
            "accept_prepared_input",
            "reject_preparation",
            "record_external_handoff",
        ),
    )
