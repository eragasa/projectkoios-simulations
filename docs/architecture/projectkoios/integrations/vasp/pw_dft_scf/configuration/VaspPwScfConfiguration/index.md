# `VaspPwScfConfiguration`

Immutable VASP-native SCF controls:

- `system_label`, `poscar_comment`, and `algorithm`: built-in strings;
- `maximum_electronic_steps`: positive built-in integer;
- `smearing_method`: built-in integer native selector;
- `electronic_tolerance_ev`: positive finite built-in float in eV;
- `smearing_width_ev`: nonnegative finite built-in float in eV; and
- `nonlocal_projector_evaluation_space`: `VaspNonlocalProjectorEvaluationSpace`.

Construction and typed decoding reject booleans and numeric strings as numeric
controls. No numeric coercion is performed. Nonfinite floating values, including
overflow to infinity before construction, raise `ValueError`; wrong scalar types
raise `TypeError`. Negative integer smearing selectors remain permitted.

Spin treatment belongs to the calculator-neutral simulation declaration, not this
configuration. Configuration does not establish convergence, scientific adequacy,
or execution authority.
