from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

import numpy as np

from projectkoios.integrations.quantumespresso.pseudopotential import (
    QePwPseudopotential,
)
from projectkoios.integrations.quantumespresso.pw.calculation import (
    QePwCalculationEnum,
)
from projectkoios.integrations.quantumespresso.pw.inputfile.model import (
    ControlBlock,
    QePwInputFile,
)
from projectkoios.integrations.quantumespresso.pw.simulation import (
    QuantumEspressoSimulation,
)
from projectkoios.physkit.periodic import DirectLattice3D
from projectkoios.physkit.periodic.unit_cell import Atom, AtomicBasis, UnitCell
from projectkoios.physkit.units import (
    PhysicalUnit,
    ScalarQuantity,
    Unitless,
    VectorQuantity,
)
from projectkoios.simulations.calculator import CalculatorIntegrationEnum


class QuantumEspressoSimulationTest(unittest.TestCase):
    def test_bundle_retains_input_and_exact_pseudopotential_identity(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_file = _input_file()
            pseudopotential = _pseudopotential(
                Path(temporary_directory), "Si.upf", b"silicon UPF"
            )

            simulation = QuantumEspressoSimulation(
                input_file=input_file,
                pseudopotentials=(pseudopotential,),
            )

        self.assertIs(simulation.input_file, input_file)
        self.assertIs(simulation.pseudopotentials[0], pseudopotential)
        self.assertEqual(simulation.input_filename, "pw.in")
        self.assertEqual(simulation.output_filename, "pw.out")

    def test_bundle_rejects_duplicate_species(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            first = _pseudopotential(root, "Si-a.upf", b"a")
            second = _pseudopotential(root, "Si-b.upf", b"b")

            with self.assertRaisesRegex(ValueError, "symbols must be unique"):
                QuantumEspressoSimulation(
                    input_file=_input_file(),
                    pseudopotentials=(first, second),
                )


def _input_file() -> QePwInputFile:
    return QePwInputFile(
        control_block=ControlBlock(calculation=QePwCalculationEnum.SCF),
        unit_cell=_si_unit_cell(),
        groups=(),
    )


def _pseudopotential(
    root: Path,
    filename: str,
    content: bytes,
) -> QePwPseudopotential:
    path = root / filename
    path.write_bytes(content)
    return QePwPseudopotential(
        symbol="Si",
        exchange_correlation="PBE",
        formalism="ONCVPSP",
        relativistic_treatment="scalar-relativistic",
        valence_electrons=4,
        calculator=CalculatorIntegrationEnum.QUANTUM_ESPRESSO,
        filename=filename,
        sha256=hashlib.sha256(content).hexdigest(),
        byte_size=len(content),
        path=path,
    )


def _si_unit_cell() -> UnitCell:
    return UnitCell(
        direct_lattice=DirectLattice3D(
            a1=np.array([1.0, 0.0, 0.0]),
            a2=np.array([0.0, 1.0, 0.0]),
            a3=np.array([0.0, 0.0, 1.0]),
        ),
        lattice_parameter=ScalarQuantity(5.43, PhysicalUnit("angstrom")),
        atomic_basis=AtomicBasis(
            atoms=(
                Atom(
                    symbol="Si",
                    position_fractional=VectorQuantity(np.zeros(3), Unitless()),
                ),
            )
        ),
    )


if __name__ == "__main__":
    unittest.main()
