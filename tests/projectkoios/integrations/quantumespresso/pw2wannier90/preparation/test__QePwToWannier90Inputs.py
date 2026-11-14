from __future__ import annotations

import unittest
from dataclasses import replace

from projectkoios.integrations.quantumespresso.pw2wannier90.configuration import (  # noqa: E501
    QePw2Wannier90InputConfiguration,
    QePw2Wannier90Mode,
    QePw2Wannier90SpinComponent,
)
from projectkoios.integrations.quantumespresso.pw2wannier90.preparation import (  # noqa: E501
    QePwToWannier90Inputs,
)


class QePwToWannier90InputsTest(unittest.TestCase):
    def test_prepares_explicit_converter_input_and_dependencies(self) -> None:
        prepared_inputs = QePwToWannier90Inputs(
            configuration=_configuration()
        ).prepare()

        self.assertEqual(
            prepared_inputs.input_file.text,
            "&INPUTPP\n"
            "    prefix = 'system'\n"
            "    outdir = './tmp/'\n"
            "    seedname = 'silicon'\n"
            "    spin_component = 'none'\n"
            "    wan_mode = 'standalone'\n"
            "    write_amn = .true.\n"
            "    write_mmn = .true.\n"
            "    write_unk = .false.\n"
            "    write_spn = .false.\n"
            "/\n",
        )
        self.assertEqual(prepared_inputs.nnkp_filename, "silicon.nnkp")
        self.assertEqual(prepared_inputs.nnkp_sha256, "a" * 64)
        self.assertEqual(
            prepared_inputs.parent_nscf_saved_state_manifest_sha256,
            "b" * 64,
        )
        self.assertEqual(
            prepared_inputs.required_output_filenames,
            ("silicon.amn", "silicon.mmn", "silicon.eig"),
        )

    def test_prepared_inputs_reject_unsafe_or_inexact_identity_fields(self) -> None:
        prepared_inputs = QePwToWannier90Inputs(
            configuration=_configuration()
        ).prepare()

        with self.assertRaises(ValueError):
            replace(
                prepared_inputs.input_file,
                filename="../escaped.in",
            )

        invalid_values = (
            {"nnkp_filename": "../escaped.nnkp"},
            {"nnkp_sha256": "not-a-hash"},
            {"nnkp_byte_size": -1},
            {"required_output_filenames": ("pw2wan.in",)},
        )
        for values in invalid_values:
            with self.subTest(values=values), self.assertRaises(ValueError):
                replace(prepared_inputs, **values)

    def test_rejects_disabled_required_overlap_output(self) -> None:
        with self.assertRaisesRegex(ValueError, "requires AMN and MMN"):
            replace(_configuration(), write_mmn=False)

    def test_rejects_unimplemented_optional_output(self) -> None:
        with self.assertRaisesRegex(NotImplementedError, "UNK and SPN"):
            replace(_configuration(), write_unk=True)

    def test_rejects_nnkp_name_that_disagrees_with_seedname(self) -> None:
        with self.assertRaisesRegex(ValueError, "must match seedname"):
            replace(_configuration(), nnkp_filename="other.nnkp")


def _configuration() -> QePw2Wannier90InputConfiguration:
    return QePw2Wannier90InputConfiguration(
        prefix="system",
        outdir="./tmp/",
        seedname="silicon",
        spin_component=QePw2Wannier90SpinComponent.none,
        mode=QePw2Wannier90Mode.standalone,
        write_amn=True,
        write_mmn=True,
        write_unk=False,
        write_spn=False,
        input_filename="pw2wan.in",
        nnkp_filename="silicon.nnkp",
        nnkp_sha256="a" * 64,
        nnkp_byte_size=1234,
        parent_nscf_saved_state_manifest_sha256="b" * 64,
    )


if __name__ == "__main__":
    unittest.main()
