# `projectkoios.simulations.dft.pw.relaxation.integration`

Defines the simulation-owned abstract input-preparation contract, fail-closed
registry, and integration-selecting preparer. Integrations return the shared exact
`CalculatorInputRecord`; no relaxation-specific rendered-input record remains.

## Public symbols

- `PwDftRelaxationIntegration`
- `PwDftRelaxationIntegrationRegistry`
- `PwDftRelaxationInputPreparer`
