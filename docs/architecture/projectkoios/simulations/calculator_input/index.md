# Exact prepared calculator inputs

## Status

An initial protected-core implementation now provides exact artifacts, exact
external requirements, source references, and the content-addressed
`CalculatorInputRecord`. Maintained QE/VASP SCF and relaxation preparers emit
this record directly from exact native bytes and external requirements.

## Purpose

A `CalculatorInputRecord` answers:

```text
Which exact calculator input files and required external files were prepared
from which exact simulation specification for which integration?
```

It is immutable pre-execution evidence. It does not authorize execution, prove
that required files are installed, or record a result.

## Record contents

The record contains:

- complete `SimulationRecord` identity through an acyclic content reference;
- `CalculatorIntegrationEnum`;
- calculator-input representation and schema version;
- ordered rendered `CalculatorInputArtifact` records;
- ordered exact `CalculatorExternalInputRequirement` records;
- byte size and SHA-256 for each rendered artifact;
- deterministic aggregate identity; and
- immutable preparation provenance.

A rendered artifact carries a logical basename, role, media type, byte size,
SHA-256, and bytes or an exact storage reference. An external requirement carries
its scientific role and complete pseudopotential or other required-file
identity, never only a local basename.

## Input translation

QE, VASP, and other integrations translate neutral scientific specifications
into native input files. Public Python APIs expose initialized input preparers
and assemblers; architecture prose uses “calculator-input translation,”
“input assembly,” and “input preparation.”

The outward integration creates the native files and returns a neutral
`CalculatorInputRecord`. The protected record contains no QE namelist object,
VASP INCAR model, executable path, scratch directory, or credential.

## Translation ownership

The record does not duplicate translation behavior as string-keyed metadata.
Typed neutral specifications, provider-native input objects, and initialized
assemblers own charge, spin, sampling, convergence, and structure translation.
The source reference authenticates the exact neutral specification, while the
artifacts authenticate the exact rendered native bytes. Therefore values such
as `delta_n_electrons` and spin-polarized doublet intent remain authenticated by
the specification instead of being copied into a second generic mapping object.

## Relationship to evidence

```text
SimulationRecord -> CalculatorInputRecord -> authorized execution
                                             |
                                             v
                                  SimulationEvidenceRecord
```

Evidence references the complete prepared-input identity. A rerendered input
with changed bytes is a different record even when the stable simulation ID is
unchanged.

## Non-goals

This package does not choose a calculator, discover executables, resolve local
paths, authorize a run, parse outputs, manage retries, or decide scientific
acceptance.

See [`implementation.md`](implementation.md) for the planned schema and
migration and [`schematics.md`](schematics.md) for preparation and authority
flows.
