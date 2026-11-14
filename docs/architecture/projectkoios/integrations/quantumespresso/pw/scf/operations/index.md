# QE SCF operation boundaries

## Status

The maintained implementation exposes distinct preparation, parsing,
normalization, retained-artifact extraction, and execution boundaries:

- `QeScfInputPreparer(configuration=...).prepare(request, structure)` translates
  calculator-neutral SCF intent and renders deterministic QE input, returning an
  exact `CalculatorInputRecord`;
- `QeScfOutputParser.action(request=...)` parses bounded supplied native stream
  bytes without filesystem or process access;
- `QeScfNormalizer.action(request=...)` maps parsed provider records and exact
  execution lineage into `QeScfData` and its calculator-neutral
  `PwDftScfObservation`;
- `QeScfDataExtractor.extract(...)` loads bounded retained artifacts and
  delegates to the same parsing and normalization behavior; and
- `QePwSimulationExecutor(...).execute()` stages verified inputs and performs a
  separately authorized `pw.x` process attempt.

These operations do not own scientific acceptance.

## Calculator-input preparation

Preparation maps an authoritative `PwDftScfRequest`, authenticated
`StructureResolution`, and explicit `QePwConfiguration` into provider-native
input bytes and exact external requirements. The returned
`CalculatorInputRecord` retains the canonical specification reference,
preparation provenance, artifact byte identities, and pseudopotential
requirements.

Preparation may resolve supported neutral fields into QE fields, reject intent
that the maintained native model cannot represent exactly, and render the
validated model as deterministic `pw.in` bytes. It must not discover local
files, stage artifacts, authorize execution, run `pw.x`, parse outputs, or
accept a result.

## Native-output parsing

Parsing decodes exact supplied QE-native bytes into provider-native records. It
owns token recognition, native field names and units, explicit optionality,
bounds, and malformed-input failure. It preserves the exact artifact identity
associated with each supplied payload.

Artifact lookup and file reading are not parsing. The retained-artifact
extractor performs bounded loading before invoking the parser. Parsing must not
invent missing values, treat `JOB DONE` alone as complete execution evidence,
convert a native fact into scientific acceptance, or authorize another action.

## Normalization

Normalization maps parsed provider-native records and exact execution lineage
into calculator-neutral records. For QE SCF, the principal neutral record is
`PwDftScfObservation`, retained inside `QeScfData` together with native sources
and mechanical consistency observations.

Normalization owns explicit semantic adaptation such as unit conversion, sign
conventions, unavailable-value handling, and provider-to-neutral field meaning.
It must not alter retained bytes, repair a failed execution, choose convergence
thresholds, declare provider candidacy, decide campaign acceptance, or grant
execution authority.

## Adjacent responsibilities

The boundaries above exclude:

- artifact resolution and staging;
- calculator execution without explicit authority;
- immutable retention of inputs, outputs, manifests, or evidence;
- workflow occurrence, attempt, and terminal-delivery correlation; and
- provider qualification or scientific acceptance.

No prepared input, parsed record, normalized observation, manifest, candidate,
or successful prior run grants authority for an adjacent operation.

## End-to-end flow

```text
neutral SCF request + authenticated structure + QE configuration
    -> calculator-input preparation and deterministic rendering
    -> exact CalculatorInputRecord
    -> separately authorized staging and pw.x execution
    -> immutable native bytes and execution evidence
    -> native-output parsing
    -> normalization with exact lineage
    -> neutral observation and evidence
    -> separately owned qualification or scientific acceptance
```

Every transition preserves exact source identity. Replay may repeat preparation,
parsing, or normalization over immutable supplied inputs without implying that a
calculator execution occurred again.
