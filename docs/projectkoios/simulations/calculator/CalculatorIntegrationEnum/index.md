# `CalculatorIntegrationEnum`

Select one reviewed calculator integration from a closed wire vocabulary.

## Members

- `QUANTUM_ESPRESSO` maps to `"quantum-espresso"`;
- `VASP` maps to `"vasp"`; and
- `ABINIT` maps to `"abinit"`.

Use `to_wire()` and `from_wire()` at serialization boundaries. The enum does not
identify an executable, installation, version, execution environment, workflow
occurrence, or scientific result.
