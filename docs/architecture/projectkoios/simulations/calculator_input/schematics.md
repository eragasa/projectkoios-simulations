# Prepared calculator-input schematics

## Preparation flow

```text
exact SimulationRecord
        |
        v
outward QE / VASP / other input translator
        |
        +--> rendered native input bytes
        +--> exact external-file requirements
        |
        v
neutral CalculatorInputRecord
```

The translator is outward; the returned immutable record is protected-core data.

## Content identity

```text
CalculatorInputRecord
  simulation content reference
  integration identity
  input representation + schema
  ordered rendered artifacts {role, basename, bytes, size, SHA-256}
  ordered external requirements {role, exact file identity}
  preparation provenance
```

Any changed file bytes, order, external identity, integration, or source
simulation creates a different complete record. Charge, spin, convergence, and
sampling translation remains behavior of typed provider assemblers rather than
a generic key/value child record.

## Execution and evidence boundary

```text
CalculatorInputRecord
        |
        +----------------X----------------> calculator executable
        |
        v
external authorization and deployment resolution
        |
        v
calculator execution
        |
        v
SimulationEvidenceRecord references CalculatorInputRecord
```

The crossed edge means a prepared record alone cannot start a calculator.

## Dependency direction

```text
simulations.workflows -----------> simulations.calculator_input
integrations --------------------> simulations.calculator_input
simulations.evidence ------------> simulations.calculator_input

simulations.calculator_input -X-> integrations
simulations.calculator_input -X-> workflows
simulations.calculator_input -X-> live runtime or local deployment paths
```

## Current API boundary

```text
initialized provider assembler or preparer
  native input files + exact external requirements
        |
        v
CalculatorInputRecord with exact bytes and external identities
```

No compatibility form permits evidence to reference rendered text without exact
artifact and external-input identities.
