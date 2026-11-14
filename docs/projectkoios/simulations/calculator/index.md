# `projectkoios.simulations.calculator`

Owns the closed `CalculatorIntegrationEnum` vocabulary used to select reviewed
calculator integrations. Selection is distinct from executable identity,
installation, version, execution environment, workflow occurrence, and
scientific evidence.

Wire boundaries use explicit `to_wire()` and `from_wire()` conversion. Provider
modules use enum members directly rather than declaring per-operation constants.

## Public symbols

- `CalculatorIntegrationEnum`
