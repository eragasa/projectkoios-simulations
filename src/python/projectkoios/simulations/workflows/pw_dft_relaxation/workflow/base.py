"""Application-facing structural-relaxation workflow status."""

from enum import StrEnum


class PwDftRelaxationWorkflowStatus(StrEnum):
    """Describe CPN progress without exposing an engine representation."""

    READY = "ready"
    AWAITING_PREPARATION = "awaiting-preparation"
    INPUT_PREPARED = "input-prepared"
    EXTERNAL_AUTHORITY_REQUIRED = "external-authority-required"
    TERMINATED = "terminated"
