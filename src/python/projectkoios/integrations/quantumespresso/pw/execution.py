"""Resolve, stage, and execute one Quantum ESPRESSO simulation."""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from projectkoios.integrations.quantumespresso.pseudopotential import (
    QePwPseudopotential,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import CalculatorInputRecord
from projectkoios.simulations.execution import (
    CalculatorExecutableBinding,
    CalculatorExecutablePreparationFailure,
    CalculatorExecutablePreparer,
    CalculatorExecutionRecord,
    CalculatorExecutionRequest,
    CalculatorExecutor,
    CalculatorPreparedExecutable,
)


@dataclass(frozen=True, slots=True)
class QePwSimulationExecutor:
    """Stage one exact prepared input before an authorized ``pw.x`` execution."""

    prepared_input: CalculatorInputRecord
    pseudopotentials: tuple[QePwPseudopotential, ...]
    executable: CalculatorExecutableBinding
    working_directory: Path
    output_filename: str = "pw.out"
    timeout_seconds: float | None = None
    execution_authorized: bool = False

    def __post_init__(self) -> None:
        if type(self.prepared_input) is not CalculatorInputRecord:
            raise TypeError("prepared_input must be a CalculatorInputRecord")
        if (
            self.prepared_input.integration_id
            is not CalculatorIntegrationEnum.QUANTUM_ESPRESSO
        ):
            raise ValueError("prepared input must target Quantum ESPRESSO")
        if self.prepared_input.representation != "quantum-espresso-pw-input":
            raise ValueError("prepared input representation must be QE pw.x input")
        if self.prepared_input.preparation_operation not in {
            "projectkoios.qe.pw.scf.prepare",
            "projectkoios.qe.pw.relaxation.prepare",
        }:
            raise ValueError(
                "prepared input operation must be a supported QE pw.x preparation"
            )
        if type(self.pseudopotentials) is not tuple or not self.pseudopotentials:
            raise ValueError("pseudopotentials must be a nonempty tuple")
        if any(type(item) is not QePwPseudopotential for item in self.pseudopotentials):
            raise TypeError("pseudopotentials must contain QePwPseudopotential values")
        if any(item.path is None for item in self.pseudopotentials):
            raise ValueError("QE PW pseudopotentials must have deployment paths")
        if type(self.executable) is not CalculatorExecutableBinding:
            raise TypeError("executable must be a CalculatorExecutableBinding")
        if not isinstance(self.working_directory, Path):
            raise TypeError("working_directory must be a Path")
        if not self.working_directory.is_dir() or self.working_directory.is_symlink():
            raise ValueError(
                "working_directory must be an existing nonsymlink directory"
            )
        if (
            type(self.output_filename) is not str
            or not self.output_filename
            or self.output_filename in {".", ".."}
            or "/" in self.output_filename
            or "\\" in self.output_filename
        ):
            raise ValueError("output_filename must be a basename")
        if self.timeout_seconds is not None and (
            type(self.timeout_seconds) is not float or self.timeout_seconds <= 0.0
        ):
            raise ValueError("timeout_seconds must be a positive float or None")
        if type(self.execution_authorized) is not bool:
            raise TypeError("execution_authorized must be a bool")
        primary_inputs = tuple(
            artifact
            for artifact in self.prepared_input.artifacts
            if artifact.role == "primary-input"
        )
        if len(primary_inputs) != 1:
            raise ValueError("QE prepared input must have one primary-input artifact")
        declared_requirements = tuple(
            sorted(
                (
                    requirement.filename,
                    requirement.sha256,
                    requirement.byte_size,
                    requirement.element_symbol,
                )
                for requirement in self.prepared_input.external_requirements
            )
        )
        bound_requirements = tuple(
            sorted(
                (item.filename, item.sha256, item.byte_size, item.symbol)
                for item in self.pseudopotentials
            )
        )
        if declared_requirements != bound_requirements:
            raise ValueError(
                "prepared external requirements must match bound pseudopotentials"
            )
        required_input_filenames = {
            *(artifact.filename for artifact in self.prepared_input.artifacts),
            *(item.filename for item in self.pseudopotentials),
        }
        execution_output_filenames = {
            self.output_filename,
            "pw.err",
            "execution.json",
            ".projectkoios-pw.x",
        }
        if len(execution_output_filenames) != 4:
            raise ValueError("QE execution output filenames must be distinct")
        if execution_output_filenames.intersection(required_input_filenames):
            raise ValueError(
                "QE execution output filenames must differ from staged input filenames"
            )

    def execute(self) -> CalculatorExecutionRecord:
        """Run ``pw.x`` or record and raise an exact-input preflight failure."""
        if not self.execution_authorized:
            raise PermissionError("Quantum ESPRESSO execution is not authorized")
        primary_input = next(
            artifact
            for artifact in self.prepared_input.artifacts
            if artifact.role == "primary-input"
        )
        staged_executable = self.working_directory / ".projectkoios-pw.x"
        request = CalculatorExecutionRequest(
            command=(str(staged_executable), "-in", primary_input.filename),
            working_directory=self.working_directory,
            stdout_filename=self.output_filename,
            stderr_filename="pw.err",
            required_input_filenames=(
                *(artifact.filename for artifact in self.prepared_input.artifacts),
                *(item.filename for item in self.pseudopotentials),
            ),
            timeout_seconds=self.timeout_seconds,
            execution_authorized=True,
        )
        executor = CalculatorExecutor()
        try:
            preparation = CalculatorExecutablePreparer(self.executable).prepare()
            if type(preparation) is CalculatorExecutablePreparationFailure:
                raise ValueError(
                    "executable preparation failed: "
                    f"{preparation.code.value}: {preparation.observed_condition}"
                )
            assert type(preparation) is CalculatorPreparedExecutable
            _copy_executable_atomic(preparation, staged_executable)
            _prepare_outdir(self.working_directory, "./tmp/")
            for artifact in self.prepared_input.artifacts:
                _write_atomic(
                    self.working_directory / artifact.filename,
                    artifact.content,
                )
            for item in self.pseudopotentials:
                if item.path is None:
                    raise AssertionError(
                        "validated QE PW pseudopotential path is unexpectedly absent"
                    )
                _copy_pseudopotential_atomic(
                    item,
                    self.working_directory / item.filename,
                )
        except (OSError, LookupError, ValueError) as error:
            executor.record_preflight_failure(request=request, error=error)
        return executor.action(request=request)


def _prepare_outdir(working_directory: Path, outdir: str | None) -> None:
    if outdir is None or outdir in {".", "./"}:
        return
    relative = Path(outdir)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("ControlBlock.outdir must remain within the working directory")
    destination = working_directory / relative
    if destination.is_symlink():
        raise ValueError("ControlBlock.outdir must not be a symbolic link")
    destination.mkdir(parents=True, exist_ok=True)


def _write_atomic(destination: Path, payload: bytes) -> None:
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            delete=False,
        ) as temporary:
            temporary_name = temporary.name
            temporary.write(payload)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, destination)
    finally:
        if temporary_name is not None and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def _copy_executable_atomic(
    prepared: CalculatorPreparedExecutable,
    destination: Path,
) -> None:
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            delete=False,
        ) as temporary:
            temporary_name = temporary.name
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(prepared.binding.path, flags)
            with os.fdopen(descriptor, "rb") as stream:
                shutil.copyfileobj(stream, temporary)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.chmod(temporary_name, 0o500)
        # No-replace publication preserves a pre-existing attempt artifact.
        os.link(temporary_name, destination)
        binding = CalculatorExecutableBinding(
            identity=prepared.binding.identity,
            path=destination,
        )
        verification = CalculatorExecutablePreparer(binding).prepare()
        if type(verification) is CalculatorExecutablePreparationFailure:
            raise ValueError(
                "staged executable verification failed: "
                f"{verification.code.value}: {verification.observed_condition}"
            )
    finally:
        if temporary_name is not None and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def _copy_pseudopotential_atomic(
    pseudopotential: QePwPseudopotential,
    destination: Path,
) -> None:
    source = pseudopotential.path
    if source is None:
        raise AssertionError(
            "validated QE PW pseudopotential path is unexpectedly absent"
        )
    if not source.exists():
        raise FileNotFoundError(f"deployed pseudopotential is unavailable: {source}")
    pseudopotential.verify_path(source)
    temporary_name: str | None = None
    try:
        digest = hashlib.sha256()
        byte_size = 0
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            delete=False,
        ) as temporary:
            temporary_name = temporary.name
            with source.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    temporary.write(chunk)
                    digest.update(chunk)
                    byte_size += len(chunk)
            if byte_size != pseudopotential.byte_size:
                raise ValueError(
                    "staged pseudopotential byte size must match byte_size"
                )
            if digest.hexdigest() != pseudopotential.sha256:
                raise ValueError("staged pseudopotential SHA-256 must match sha256")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, destination)
    finally:
        if temporary_name is not None and os.path.exists(temporary_name):
            os.unlink(temporary_name)
