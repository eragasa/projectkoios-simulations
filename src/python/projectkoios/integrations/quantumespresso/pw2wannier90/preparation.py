"""Prepare deterministic ``pw2wannier90.x`` native input."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from projectkoios.integrations.quantumespresso.pw2wannier90.configuration import (  # noqa: E501
    QePw2Wannier90InputConfiguration,
)

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def _logical(value: bool) -> str:
    return ".true." if value else ".false."


@dataclass(frozen=True, slots=True)
class QePwToWannier90InputFile:
    """Represent one deterministic ``pw2wannier90.x`` input file."""

    filename: str
    text: str

    def __post_init__(self) -> None:
        if type(self.filename) is not str or _NAME.fullmatch(self.filename) is None:
            raise ValueError("filename must be a safe basename")
        if type(self.text) is not str or not self.text.endswith("\n"):
            raise ValueError("text must be a newline-terminated string")


@dataclass(frozen=True, slots=True)
class QePwToWannier90PreparedInputs:
    """Bind the native input file to exact NNKP and saved-state identities."""

    input_file: QePwToWannier90InputFile
    prefix: str
    outdir: str
    seedname: str
    nnkp_filename: str
    nnkp_sha256: str
    nnkp_byte_size: int
    parent_nscf_saved_state_manifest_sha256: str
    required_output_filenames: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.input_file) is not QePwToWannier90InputFile:
            raise TypeError("input_file must be a QePwToWannier90InputFile")
        for label, value in (("prefix", self.prefix), ("seedname", self.seedname)):
            if type(value) is not str or _NAME.fullmatch(value) is None:
                raise ValueError(f"{label} must be a safe native name")
        outdir = Path(self.outdir)
        if (
            type(self.outdir) is not str
            or not self.outdir
            or self.outdir != self.outdir.strip()
            or "'" in self.outdir
            or outdir.is_absolute()
            or outdir in {Path("."), Path("")}
            or ".." in outdir.parts
        ):
            raise ValueError("outdir must be a safe non-current relative path")
        if (
            type(self.nnkp_filename) is not str
            or _NAME.fullmatch(self.nnkp_filename) is None
            or self.nnkp_filename != f"{self.seedname}.nnkp"
        ):
            raise ValueError("nnkp_filename must be a safe seedname-matched basename")
        if type(self.nnkp_byte_size) is not int or self.nnkp_byte_size <= 0:
            raise ValueError("nnkp_byte_size must be positive")
        for label, value in (
            ("nnkp_sha256", self.nnkp_sha256),
            (
                "parent_nscf_saved_state_manifest_sha256",
                self.parent_nscf_saved_state_manifest_sha256,
            ),
        ):
            if type(value) is not str or _SHA256.fullmatch(value) is None:
                raise ValueError(f"{label} must be lowercase SHA-256")
        if type(self.required_output_filenames) is not tuple or not (
            self.required_output_filenames
        ):
            raise ValueError("required_output_filenames must be nonempty")
        if len(set(self.required_output_filenames)) != len(
            self.required_output_filenames
        ):
            raise ValueError("required output filenames must be unique")
        if any(
            type(filename) is not str or _NAME.fullmatch(filename) is None
            for filename in self.required_output_filenames
        ):
            raise ValueError("required output filenames must be safe basenames")
        occupied = {
            self.input_file.filename,
            self.nnkp_filename,
        }
        if occupied.intersection(self.required_output_filenames):
            raise ValueError(
                "required output filenames must differ from input filenames"
            )


@dataclass(frozen=True, slots=True)
class QePwToWannier90Inputs:
    """Own converter configuration and expose one argument-free preparation."""

    configuration: QePw2Wannier90InputConfiguration

    def __post_init__(self) -> None:
        if type(self.configuration) is not QePw2Wannier90InputConfiguration:
            raise TypeError("configuration must be a QePw2Wannier90InputConfiguration")

    def prepare(self) -> QePwToWannier90PreparedInputs:
        """Return the exact native input file and declared dependencies."""
        return _QePwToWannier90InputsPreparer(self.configuration).prepare()


@dataclass(frozen=True, slots=True)
class _QePwToWannier90InputsPreparer:
    """Implement deterministic converter-input preparation."""

    configuration: QePw2Wannier90InputConfiguration

    def __post_init__(self) -> None:
        if type(self.configuration) is not QePw2Wannier90InputConfiguration:
            raise TypeError("configuration must be a QePw2Wannier90InputConfiguration")

    def prepare(self) -> QePwToWannier90PreparedInputs:
        """Return deterministic ``&INPUTPP`` text and exact dependencies."""
        configuration = self.configuration
        lines = (
            "&INPUTPP",
            f"    prefix = '{configuration.prefix}'",
            f"    outdir = '{configuration.outdir}'",
            f"    seedname = '{configuration.seedname}'",
            f"    spin_component = '{configuration.spin_component.value}'",
            f"    wan_mode = '{configuration.mode.value}'",
            f"    write_amn = {_logical(configuration.write_amn)}",
            f"    write_mmn = {_logical(configuration.write_mmn)}",
            f"    write_unk = {_logical(configuration.write_unk)}",
            f"    write_spn = {_logical(configuration.write_spn)}",
            "/",
        )
        required_outputs = [
            f"{configuration.seedname}.amn",
            f"{configuration.seedname}.mmn",
            f"{configuration.seedname}.eig",
        ]
        return QePwToWannier90PreparedInputs(
            input_file=QePwToWannier90InputFile(
                filename=configuration.input_filename,
                text="\n".join(lines) + "\n",
            ),
            prefix=configuration.prefix,
            outdir=configuration.outdir,
            seedname=configuration.seedname,
            nnkp_filename=configuration.nnkp_filename,
            nnkp_sha256=configuration.nnkp_sha256,
            nnkp_byte_size=configuration.nnkp_byte_size,
            parent_nscf_saved_state_manifest_sha256=(
                configuration.parent_nscf_saved_state_manifest_sha256
            ),
            required_output_filenames=tuple(required_outputs),
        )
