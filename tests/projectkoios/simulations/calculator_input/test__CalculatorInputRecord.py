from __future__ import annotations

import hashlib

import pytest

from projectkoios.simulations.calculator import CalculatorIntegrationEnum
from projectkoios.simulations.calculator_input import (
    CalculatorExternalInputRequirement,
    CalculatorInputArtifact,
    CalculatorInputRecord,
    CalculatorInputSourceReference,
)


def test_calculator_input_record_has_deterministic_content_identity() -> None:
    content = b"&CONTROL\n calculation='scf'\n/\n"
    record = CalculatorInputRecord(
        input_id="si-p-neutral-scf-qe",
        schema_version=1,
        source=CalculatorInputSourceReference(
            simulation_id="si-p-neutral-scf",
            representation="projectkoios.pw-dft-scf+json",
            schema_version=1,
            byte_size=512,
            sha256="1" * 64,
        ),
        integration_id=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        calculator_name="Quantum ESPRESSO pw.x",
        calculator_version_constraint=">=7.4,<8",
        representation="quantum-espresso-pw-input",
        artifacts=(
            CalculatorInputArtifact(
                role="primary-input",
                filename="pw.in",
                media_type="text/plain; charset=utf-8",
                content=content,
                byte_size=len(content),
                sha256=hashlib.sha256(content).hexdigest(),
            ),
        ),
        external_requirements=(
            CalculatorExternalInputRequirement(
                role="pseudopotential",
                stable_id="Si.upf",
                filename="Si.upf",
                format="upf",
                byte_size=1024,
                sha256="2" * 64,
                provenance="SSSP efficiency release 1.3.0",
                element_symbol="Si",
            ),
        ),
        preparation_operation="projectkoios.qe.pw.scf.render",
        preparation_version="1",
    )

    assert record.canonical_bytes.endswith(b"\n")
    assert record.byte_size == len(record.canonical_bytes)
    assert record.sha256 == hashlib.sha256(record.canonical_bytes).hexdigest()
    assert b"&CONTROL" not in record.canonical_bytes
    assert not hasattr(record, "execution_authorized")


def test_calculator_input_record_rejects_staging_filename_collision() -> None:
    content = b"input"
    artifact = CalculatorInputArtifact(
        role="primary-input",
        filename="POTCAR",
        media_type="text/plain",
        content=content,
        byte_size=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
    )
    external_requirement = CalculatorExternalInputRequirement(
        role="pseudopotential",
        stable_id="Si.POTCAR",
        filename="POTCAR",
        format="potcar",
        byte_size=1024,
        sha256="2" * 64,
        provenance="operator-supplied exact artifact",
        element_symbol="Si",
    )

    with pytest.raises(ValueError, match="distinct filenames"):
        CalculatorInputRecord(
            input_id="si-p-neutral-scf-vasp",
            schema_version=1,
            source=CalculatorInputSourceReference(
                simulation_id="si-p-neutral-scf",
                representation="projectkoios.pw-dft-scf+json",
                schema_version=1,
                byte_size=512,
                sha256="1" * 64,
            ),
            integration_id=CalculatorIntegrationEnum.VASP,
            calculator_name="VASP",
            calculator_version_constraint=">=6,<7",
            representation="vasp-input-set",
            artifacts=(artifact,),
            external_requirements=(external_requirement,),
            preparation_operation="projectkoios.vasp.pw.scf.prepare",
            preparation_version="1",
        )


def test_calculator_input_artifact_rejects_content_digest_mismatch() -> None:
    with pytest.raises(ValueError, match="must match content"):
        CalculatorInputArtifact(
            role="primary-input",
            filename="pw.in",
            media_type="text/plain",
            content=b"input",
            byte_size=5,
            sha256="0" * 64,
        )
