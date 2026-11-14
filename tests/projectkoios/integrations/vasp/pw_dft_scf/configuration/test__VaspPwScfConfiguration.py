from __future__ import annotations

from dataclasses import replace

import pytest

from projectkoios.integrations.vasp.pw_dft_scf.configuration import (
    VaspPwScfConfiguration,
)


class TestVaspPwScfConfiguration:
    @pytest.mark.parametrize(
        "field_name", ("maximum_electronic_steps", "smearing_method")
    )
    @pytest.mark.parametrize("value", (True, False, 2.0, "2"))
    def test_rejects_non_integer_controls(
        self, field_name: str, value: bool | float | str
    ) -> None:
        with pytest.raises(TypeError, match=field_name):
            replace(VaspPwScfConfiguration(), **{field_name: value})

    @pytest.mark.parametrize(
        "field_name", ("electronic_tolerance_ev", "smearing_width_ev")
    )
    @pytest.mark.parametrize("value", (True, False, 1, "1.0"))
    def test_rejects_non_float_energy_controls(
        self, field_name: str, value: bool | int | str
    ) -> None:
        with pytest.raises(TypeError, match=field_name):
            replace(VaspPwScfConfiguration(), **{field_name: value})

    def test_rejects_mutable_smearing_control(self) -> None:
        with pytest.raises(TypeError, match="smearing_method"):
            VaspPwScfConfiguration(smearing_method=[])  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "field_name", ("system_label", "poscar_comment", "algorithm")
    )
    @pytest.mark.parametrize("value", (True, 42, None))
    def test_rejects_non_string_labels(
        self, field_name: str, value: bool | int | None
    ) -> None:
        with pytest.raises(TypeError, match=field_name):
            replace(VaspPwScfConfiguration(), **{field_name: value})

    @pytest.mark.parametrize(
        "field_name", ("electronic_tolerance_ev", "smearing_width_ev")
    )
    @pytest.mark.parametrize("value", (float("nan"), float("inf"), -float("inf")))
    def test_rejects_nonfinite_energy_controls(
        self, field_name: str, value: float
    ) -> None:
        with pytest.raises(ValueError, match=field_name):
            replace(VaspPwScfConfiguration(), **{field_name: value})

    def test_preserves_valid_scalar_controls_without_coercion(self) -> None:
        configuration = VaspPwScfConfiguration(
            maximum_electronic_steps=60,
            smearing_method=-1,
            smearing_width_ev=0.0,
        )

        assert configuration.maximum_electronic_steps == 60
        assert configuration.smearing_method == -1
        assert configuration.smearing_width_ev == 0.0
        assert type(configuration.maximum_electronic_steps) is int
        assert type(configuration.smearing_method) is int
        assert type(configuration.smearing_width_ev) is float

    def test_round_trips_scalar_controls_through_typed_serialization(self) -> None:
        configuration = VaspPwScfConfiguration()

        restored = VaspPwScfConfiguration.from_dict(configuration.to_dict())

        assert restored == configuration
