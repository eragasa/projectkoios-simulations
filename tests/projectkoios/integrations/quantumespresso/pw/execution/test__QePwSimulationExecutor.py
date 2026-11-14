from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from projectkoios.integrations.quantumespresso.pseudopotential import (
    QePwPseudopotential,
)
from projectkoios.integrations.quantumespresso.pw.execution import (
    QePwSimulationExecutor,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import (
    CalculatorExternalInputRequirement,
    CalculatorInputArtifact,
    CalculatorInputRecord,
    CalculatorInputSourceReference,
)
from projectkoios.simulations.dft.pseudopotential.library import PseudopotentialLibrary
from projectkoios.simulations.execution import (
    CalculatorExecutionError,
    CalculatorExecutor,
    ExecutionStatus,
)
from tests.projectkoios.integrations.quantumespresso.pw.execution.support import (
    executable_binding,
)

pytestmark = pytest.mark.integration


class QePwSimulationExecutorTest(unittest.TestCase):
    def test_rejects_output_filename_that_would_overwrite_staged_input(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            working_directory = root / "run"
            working_directory.mkdir()
            prepared, pseudopotential = _prepared_input_and_pseudopotential(root)

            with self.assertRaisesRegex(ValueError, "differ from staged input"):
                QePwSimulationExecutor(
                    prepared_input=prepared,
                    pseudopotentials=(pseudopotential,),
                    executable=executable_binding(Path(sys.executable)),
                    working_directory=working_directory,
                    output_filename="pw.in",
                )

    def test_rejects_execution_without_explicit_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            working_directory = root / "run"
            working_directory.mkdir()
            prepared, pseudopotential = _prepared_input_and_pseudopotential(root)

            with self.assertRaisesRegex(PermissionError, "not authorized"):
                QePwSimulationExecutor(
                    prepared_input=prepared,
                    pseudopotentials=(pseudopotential,),
                    executable=executable_binding(Path(sys.executable)),
                    working_directory=working_directory,
                ).execute()

            self.assertEqual(tuple(working_directory.iterdir()), ())

    def test_accepts_relaxation_preparation_before_authorization_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            working_directory = root / "run"
            working_directory.mkdir()
            prepared, pseudopotential = _prepared_input_and_pseudopotential(
                root,
                preparation_operation="projectkoios.qe.pw.relaxation.prepare",
            )

            with self.assertRaisesRegex(PermissionError, "not authorized"):
                QePwSimulationExecutor(
                    prepared_input=prepared,
                    pseudopotentials=(pseudopotential,),
                    executable=executable_binding(Path(sys.executable)),
                    working_directory=working_directory,
                ).execute()

    def test_stages_exact_bytes_from_an_accepted_in_root_file_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            working_directory = root / "run"
            working_directory.mkdir()
            prepared, pseudopotential = _prepared_input_and_pseudopotential(root)
            assert pseudopotential.path is not None
            alias = pseudopotential.path
            target = alias.parent / "artifacts" / "canonical.upf"
            target.parent.mkdir()
            alias.rename(target)
            alias.symlink_to(target)
            required = replace(pseudopotential, path=None)
            resolved = PseudopotentialLibrary(alias.parent).resolve(required)
            deployed = required.at_path(resolved)

            # Exercise staging but intercept the process boundary: no QE runs.
            with (
                patch.object(
                    CalculatorExecutor,
                    "action",
                    autospec=True,
                    side_effect=RuntimeError("process launch intercepted"),
                ) as launch,
                self.assertRaisesRegex(RuntimeError, "process launch intercepted"),
            ):
                QePwSimulationExecutor(
                    prepared_input=prepared,
                    pseudopotentials=(deployed,),
                    executable=executable_binding(Path(sys.executable)),
                    working_directory=working_directory,
                    execution_authorized=True,
                ).execute()

            launch.assert_called_once()
            self.assertEqual(resolved, alias)
            staged = working_directory / deployed.filename
            self.assertTrue(staged.is_file())
            self.assertFalse(staged.is_symlink())
            self.assertEqual(staged.read_bytes(), target.read_bytes())
            self.assertEqual(staged.stat().st_size, deployed.byte_size)
            self.assertEqual(
                hashlib.sha256(staged.read_bytes()).hexdigest(), deployed.sha256
            )
            self.assertFalse((working_directory / "pw.out").exists())

    def test_records_changed_deployed_bytes_without_starting_qe(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            working_directory = root / "run"
            working_directory.mkdir()
            prepared, pseudopotential = _prepared_input_and_pseudopotential(root)
            executor = QePwSimulationExecutor(
                prepared_input=prepared,
                pseudopotentials=(pseudopotential,),
                executable=executable_binding(Path(sys.executable)),
                working_directory=working_directory,
                execution_authorized=True,
            )
            assert pseudopotential.path is not None
            pseudopotential.path.write_bytes(b"x" * pseudopotential.byte_size)

            with self.assertRaises(CalculatorExecutionError) as caught:
                executor.execute()

            self.assertIs(
                caught.exception.record.status,
                ExecutionStatus.failed_preflight,
            )
            self.assertEqual(caught.exception.record.error_type, "ValueError")
            self.assertIn(
                "SHA-256 must match",
                caught.exception.record.error_message or "",
            )
            self.assertTrue(caught.exception.record_path.is_file())
            self.assertFalse((working_directory / pseudopotential.filename).exists())
            self.assertFalse((working_directory / "pw.out").exists())

    def test_records_missing_deployed_artifact_without_starting_qe(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            working_directory = root / "run"
            working_directory.mkdir()
            prepared, pseudopotential = _prepared_input_and_pseudopotential(root)
            executor = QePwSimulationExecutor(
                prepared_input=prepared,
                pseudopotentials=(pseudopotential,),
                executable=executable_binding(Path(sys.executable)),
                working_directory=working_directory,
                execution_authorized=True,
            )
            assert pseudopotential.path is not None
            pseudopotential.path.unlink()

            with self.assertRaises(CalculatorExecutionError) as caught:
                executor.execute()

            self.assertIs(
                caught.exception.record.status,
                ExecutionStatus.failed_preflight,
            )
            self.assertEqual(caught.exception.record.error_type, "FileNotFoundError")
            self.assertTrue(caught.exception.record_path.is_file())
            self.assertFalse((working_directory / "pw.out").exists())


def _prepared_input_and_pseudopotential(
    root: Path,
    *,
    preparation_operation: str = "projectkoios.qe.pw.scf.prepare",
) -> tuple[CalculatorInputRecord, QePwPseudopotential]:
    pseudopotential = _pseudopotential(root)
    content = (
        b"&CONTROL\n calculation = 'scf'\n pseudo_dir = './'\n outdir = './tmp/'\n/\n"
    )
    prepared = CalculatorInputRecord(
        input_id="Si.QE.PreparedInput",
        schema_version=1,
        source=CalculatorInputSourceReference(
            simulation_id="Si.QE.SCF",
            representation="projectkoios.pw-dft-scf+json",
            schema_version=1,
            byte_size=100,
            sha256="1" * 64,
        ),
        integration_id=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        calculator_name="Quantum ESPRESSO pw.x",
        calculator_version_constraint=">=7.5,<8",
        representation="quantum-espresso-pw-input",
        artifacts=(
            CalculatorInputArtifact(
                role="primary-input",
                filename="pw.in",
                media_type="text/plain; charset=us-ascii",
                content=content,
                byte_size=len(content),
                sha256=hashlib.sha256(content).hexdigest(),
            ),
        ),
        external_requirements=(
            CalculatorExternalInputRequirement(
                role="pseudopotential",
                stable_id=f"Si.{pseudopotential.sha256}",
                filename=pseudopotential.filename,
                format="upf",
                byte_size=pseudopotential.byte_size,
                sha256=pseudopotential.sha256,
                provenance="canonical-simulation-specification:" + "1" * 64,
                element_symbol="Si",
            ),
        ),
        preparation_operation=preparation_operation,
        preparation_version="1",
    )
    return prepared, pseudopotential


def _pseudopotential(root: Path) -> QePwPseudopotential:
    content = b"expected pseudopotential"
    path = root / "library" / "Si.upf"
    path.parent.mkdir()
    path.write_bytes(content)
    return QePwPseudopotential(
        symbol="Si",
        exchange_correlation="PBE",
        formalism="ONCVPSP",
        relativistic_treatment="scalar-relativistic",
        valence_electrons=4,
        calculator=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        filename="Si.upf",
        sha256=hashlib.sha256(content).hexdigest(),
        byte_size=len(content),
        path=path,
    )


if __name__ == "__main__":
    unittest.main()
