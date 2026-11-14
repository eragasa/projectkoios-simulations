# Prepared calculator-input implementation rules

## Current module map

```text
src/python/projectkoios/simulations/calculator_input/
  __init__.py
  artifact.py
  record.py
```

- `artifact.py` defines immutable rendered-artifact and external-input
  requirement records.
- `record.py` defines source references, `CalculatorInputRecord`, and
  deterministic aggregate identity. Representation
  is an explicit nonempty string because outward integrations are extensible;
  each record's schema version qualifies its meaning.

## Acyclic simulation reference

`SimulationRecord` payloads must not depend on prepared inputs. To prevent a
cycle, `CalculatorInputRecord` stores a local immutable simulation content
reference containing stable simulation ID, representation, schema version,
byte size, and SHA-256. Its constructor or preparation action validates that
reference against the caller-supplied complete `SimulationRecord` once the
simulation-library migration supplies that record. The current constructor
validates the reference's exact identity fields but cannot resolve a simulation
catalog that does not yet exist.

## Rendered artifacts

Each `CalculatorInputArtifact` requires:

- normalized basename and semantic role;
- media type and encoding;
- exact byte size and lowercase SHA-256; and
- immutable bytes or a verified storage-independent content reference.

Filenames must be unique. Artifact filenames must also remain distinct from all
external-input filenames so preparation cannot assign two exact inputs to the
same staging destination. Ordered artifact identity is retained because some
calculator input sets use ordering semantically. The aggregate record digest is
computed from a versioned canonical document that contains every artifact and
external-input record identity.

## External inputs

An external requirement never stores only `Si.upf`, `POTCAR`, or another
basename. It binds the required role to a complete scientific file identity,
including element where applicable, format, stable ID, byte size, SHA-256, and
provenance. Machine-local resolution into a path is a separate deployment
operation and cannot change the prepared record.

## Translation ownership

`CalculatorInputRecord` does not contain a generic string-keyed translation
object. Calculator-neutral specifications own charge, spin, convergence,
sampling, and structural intent. Initialized provider assemblers own conversion
to typed native input objects, and rendered artifacts retain the exact resulting
bytes. The canonical source reference binds those two sides without duplicating
domain behavior inside protected-core data.

## Integration migration

The SCF integration protocol returns `CalculatorInputRecord` directly. QE and
VASP create the record from exact rendered bytes, canonical specification
identity, and exact pseudopotential requirements. The QE executor stages those
artifact bytes and resolves the correlated pseudopotentials from explicitly
bound, verified `QePwPseudopotential` deployment values before authorized
execution. Execution output filenames must remain distinct from every staged
input filename. The former SCF translation and rendered-input records are
removed rather than retained as compatibility APIs.

The relaxation integration protocol also returns `CalculatorInputRecord`
directly. QE relaxation preparation supplies exact rendered bytes, source
correlation, and complete pseudopotential identities. The former
relaxation-specific rendered-input and translation records are removed rather
than retained as compatibility APIs.

## Integrity and authority

Construction verifies artifact bytes against every declared digest and rejects
unknown or duplicate roles, ambiguous external requirements, missing simulation
correlation, and unsupported schema versions. It performs no filesystem search
or executable invocation.

Possessing a `CalculatorInputRecord` is not execution authority. A separate
external runtime must still resolve deployment paths and receive explicit
calculator authorization.

## Required verification

Tests must cover deterministic aggregate identity, changed ordering, changed
bytes, duplicate basenames and roles, traversal, malformed hashes, missing
external identities, simulation-reference mismatch, typed QE/VASP charge and
spin translation behavior, and calculator-free construction.
