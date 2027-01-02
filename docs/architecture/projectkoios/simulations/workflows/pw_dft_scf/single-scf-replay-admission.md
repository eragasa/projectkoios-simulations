# Draft: source admission for single-SCF replay and comparison

**Proposed contract, not an implemented API.** Baseline: Simulations commit
`b8808f6fe3a60bb3131989dd7bd3dd23c3e49ceb`. This proposal concerns retained
Quantum ESPRESSO (QE) and VASP plane-wave SCF results only. It neither admits
existing evidence nor authorizes a calculator run.

For a given retained attempt, replay and either side of a comparison must
produce the **same verified observation from the same identified bytes**.
Moving the retained files must not change the result. Replacing a file under
the same name must not silently change it either: reject the replacement.

## Why a common check is needed

The [configuration loader](../../../../../../tools/pw_dft_scf/configuration.py)
checks the simulation reference against the resolved catalog. That proves
which specification was requested, not which calculation produced a file.

- [Single replay](../../../../../../tools/pw_dft_scf/replay.py) constructs the
  local workflow with a registration and a completion. Its replay handler
  checks the artifact ID, then calls the integration by that ID.
- [Single comparison](../../../../../../tools/pw_dft_scf/compare_single.py)
  analyzes each artifact directly and attaches the declared evaluation and
  task IDs. A check confined to the replay handler would miss this route.
- The providers already check execution status and derive identities from
  retained bytes. Those observed identities do not supply an independently
  expected identity. In particular, the VASP extractor reads execution and
  stream evidence at multiple stages and discovers optional siblings.

The proposal puts one admission check **before** either route can use an
observation. It does not add a transition to the [SCF net](cpn/index.md).

## What must be known before reading provider output

The caller supplies an independently approved, immutable Simulations source
reference for the requested use. Resolve it against an owner-approved source
inventory, not a manifest selected by the output directory. Verify the
inventory authority, revision and expected manifest identity before decoding
the manifest. A digest supplied only alongside the bytes it describes is not
an approval. If no trusted reference is available, stop.

The inventory pins the manifest, not the reverse. The manifest names the
original attempt, not future uses or its own digest. A document identity
comprises representation, schema version, exact byte count and lowercase
SHA-256 of the original bytes. An artifact identity comprises logical ID,
role, ordinal within role, media type,
byte count and SHA-256. A locator is a retrieval hint only. The manifest must
bind the following facts together, not just list independently valid files:

| Fact | Required correlation |
| --- | --- |
| Original occurrence | Provider, campaign and exact workflow declaration, evaluation ID, task ID, recurrence and selected attempt. A retry is a different attempt even with identical outputs. |
| Scientific input | Exact `SimulationRecordReference`, canonical specification source, resolved structure and provenance revision, and ordered pseudopotential requirements. Match the authenticated loader result. |
| Prepared input | Exact `CalculatorInputRecord` identity, preparation operation/version, source, rendered artifact identities and ordered external requirements. Match the specification and provider, including the actual deployed pseudopotential identities. |
| Historical execution | Exact execution record, calculator identity/version and retained evidence linking the executable identity and deployed inputs to this attempt. A command string, version constraint or successful exit is insufficient. |
| Analysis | Exact provider profile, ordered artifact inventory including optional-role decisions, parser and normalization operation/version and implementation revision, expected canonical observation identity, completion and convergence flags. |

Use retained, independently authenticated historical identities for the
executable and deployed external inputs. Do not inspect a current executable,
request licensed input bytes or rerun preparation to fill a gap. A source
that cannot establish these links is unsupported for this contract.

Keep the **original attempt** separate from the **current use**. Bind the
latter to a fresh request ID, purpose (replay or comparison), role and
ordinal (single/0, left/0 or right/1), approved source revision and exact
manifest identity. At each admission, verify that the owner still approves
this revision for this purpose and role. Reject stale or unverifiable approval;
a replay-only approval cannot cover comparison. A previous receipt grants no
permission. Never infer the selected attempt from the latest file, a matching
energy or a Workflow graph edge.

## Provider inventories

The initial profiles below are closed. Each listed required role occurs once
unless explicitly repeated. Use the indicated order within each group; keep
execution separate from the ordered native observation sources. Require
unique logical IDs and unambiguous role-to-file mapping. Equal digests alone
do not make two distinct roles interchangeable.

| Profile | Prepared and external inputs | Native observation sources, in order |
| --- | --- | --- |
| QE | One primary input under its configured filename (normally `pw.in`), then one deployed UPF identity per ordered requirement. | Recorded stdout (primary), recorded stderr. |
| VASP | `INCAR`, `KPOINTS`, `POSCAR`, then the single-species deployed `POTCAR` identity supported by the current preparer. | `OUTCAR` (primary), `vasprun.xml` if selected, stdout if recorded, stderr if recorded. |

Both require one `execution.json` with schema version 1, status `succeeded`
and integer return code zero. The manifest selects the complete inventory
before decoding this record. Check its stream names against that inventory;
never use them to discover additional files. QE requires both names. For VASP,
each stream is required if named and explicitly absent otherwise. Retain
captured failure checks: reject the source even after a zero exit if verified
VASP stdout contains `triple product of the basis vectors is negative`.
A successful process is not necessarily a completed or converged calculation.

For optional VASP XML, declare **present with identity** or **absent**.
Reject a missing declared file, an unexpected file in a declared-absent
role in the supplied evidence set, or a disagreement in the provider's
XML/OUTCAR checks for program version, atom count, k-point count or energy.
Keep the pinned provider's energy tolerance for that cross-check only. Do
not drop malformed XML and retry without it.

No QE QEXSD or saved-state input, VASP auxiliary output, or other
undeclared role is admissible in these profiles. Reject extra manifest or
supplied bundle members. Unrelated files outside the supplied bundle are
neither discovered nor consulted. In particular do not scan for `WAVECAR`,
`CHGCAR`, `LOCPOT`, `PROCAR`, `OSZICAR` or `CONTCAR`. A larger profile needs
separate review, not a directory-dependent change in behavior.

**Empty differs from absent.** A captured stream other than the primary
output may contain zero bytes. Require its ID, zero size and the SHA-256 of
the empty byte string. Do not omit the role or synthesize a newline. Require
nonempty primary output, execution record and selected XML. The existing
[`EvidenceArtifactReference`](../../../../../../src/python/projectkoios/simulations/evidence/artifact.py)
requires a positive size. Use a separate versioned stream identity in the
proposed manifest for all captured streams; do not silently loosen that
record or claim an empty stream fits it.

## One admission procedure per side

Apply all four steps to single replay and independently to each comparison
side. Finish admission before constructing the replay workflow or binding
that side's comparison result.

1. **Resolve and compare expectations.** Check current approval for this use
   before reading provider payloads. Verify each referenced document's
   identity before interpreting its contents. Match the
   declaration's `registration.evaluation_id` to the manifest evaluation ID
   and both `registration.task_id` and `completion.task_id` to the manifest
   task ID for the selected attempt. Require `completion.output_artifact_id`
   to equal the logical ID of that attempt's unique primary output: QE stdout
   or VASP `OUTCAR`. Neither a matching filename nor identical bytes under a
   different role suffice. Reject mismatches before reading provider payloads.
   Check all other correlations above. Reject unknown versions, duplicate keys,
   missing or extra fields, ambiguous IDs, invalid types, reordered roles and
   unsupported historical formats. Never create an expected manifest from the
   files under review.
2. **Acquire one bounded snapshot.** Require a closed inventory and explicit
   limits on counts, per-role bytes and aggregate bytes before allocation.
   Enforce limits while reading. Reject traversal, links, non-regular files,
   aliasing between roles, short or extra bytes and digest mismatches.
   Verify every selected provider payload before provider parsing. Keep the
   verified bytes immutable through failure checks, parsing and normalization.
   Never validate a path and then give that path to an extractor to reopen.
   The current path-based integrations alone cannot satisfy this step.
3. **Recompute the observation.** Apply the pinned outward adapter to that
   snapshot only. Check execution and any selected XML as above. Treat
   provider completion and convergence as observed flags, not inferences
   from the exit code. Match the observation's native artifact to the selected
   provider and verified primary output by logical ID, byte count and SHA-256.
   Require `observation.atom_count` to match this attempt's authenticated
   input structure: `len(resolved.unit_cell.atomic_basis.atoms)`.
   Reject a mismatch even if the observation digest matches or both sides
   report the same count. Compare the complete normalized observation to its
   expected canonical identity, including optional values, absence markers,
   unit conventions, primary artifact identity and ordered diagnostics with
   their source identities.
   Use stable logical artifact IDs, not the current storage root. Require
   exact agreement on source order, operation identity, completion and
   convergence. Numerical proximity is not an identity check.
4. **Return the verified observation and an immutable receipt together.**
   Correlate the use and attempt, expected manifest, observed inventory,
   normalization identity and observed canonical result identity. Retain the
   receipt alongside the consumer outcome, outside the net. If any check
   fails, return a source rejection identifying the stage and role, not an
   accepted receipt, a substituted result or an SCF nonconvergence event.

A separate invocation may acquire a new snapshot, but it must verify against
its approved expectations again. For the same attempt and profile the
observation identity must agree across uses; request-bound receipts differ.

## How consumers use the result

**Replay.** Admit before constructing `LocalPwDftScfWorkflow`. Keep the
existing registration, submission, completion and analysis sequence. At
analysis, recheck the action's task and primary artifact ID against the
admitted values and supply only the already verified observation. Do not
reopen the output. A faithfully reproduced incomplete or unconverged observation
still reaches the existing unsuccessful terminal branch. Missing evidence or
a mismatch never enters the lifecycle.

**Comparison.** Bind the exact comparison declaration, comparison ID, input
alignment evidence and both ordered energy-alignment declarations to the
approved pair of source references. Require the approved input-alignment
record to identify both exact specifications in order, the declared basis
for comparing them and any qualifications. A nominal `input_alignment_id`
is not proof of alignment. Admit each side independently as above;
never fill one side from the other. Bind each result to its original
occurrence and its own receipt. Only after both pass may the existing
comparator receive the ordered pair. Require completed, converged results,
equal atom counts and distinct native artifacts, including the existing
same-provider equal-digest rejection. Preserve left minus right, reference
identity, energy and qualification. If either side fails, emit no comparison.
A native-energy difference remains descriptive; admission establishes neither
physical comparability nor scientific acceptance.

## Ownership and limits

Reuse the [core evidence concepts](../../evidence/index.md) without assuming
`SimulationEvidenceRecord` alone identifies an attempt or an approved use.
Keep provider parsing and native checks in outward integrations, translation
in first-party outward adapters, neutral correlation in Simulations and
operational selection in `tools/pw_dft_scf`. Do not introduce provider objects,
local paths, commands, credentials or execution authority into reusable
workflow records. Keep the topology, facade, comparator and historical
transfer records unchanged.

This proposal does not specify pre-run admission, calculator authorization,
convergence replay, migration, a Workflow service or an Ingestion contract.
Before implementation, review the exact authority source, versioned canonical
encodings and size limits, including the stream representation and normalized
observation codec. Until then, no existing fixture or tool is certified to
meet this draft. No fallback from an admission failure to path-only replay.

## Calculator-free acceptance cases for a future implementation

Use invented, independently pinned bytes and expected observations. Exercise
source checks in replay and on each comparison side with a valid other side.
For a source rejection, require no accepted receipt for the rejected use,
no replay workflow construction and no comparator call. These are design
requirements, not test results.

| Case | Required result |
| --- | --- |
| Replay and compare one attempt from different roots | Same observation identity; different use receipts. No calculator or deployment access. |
| Replay-only approval used for comparison; or approval withdrawn before a repeat with unchanged bytes | Reject the unauthorized use before reading provider payloads, even with a prior receipt. |
| Registration names another evaluation, or both task IDs agree with each other but not the manifest | Reject before reading provider payloads. |
| Authenticated completion names QE stderr instead of stdout, or VASP stdout instead of `OUTCAR`, with otherwise valid evidence | Reject before reading provider payloads in both routes, even if the roles have identical bytes. |
| Same path and energy, different bytes; or a replacement manifest beside them | Reject against the independent expectation before provider parsing. |
| Valid files from a different retry, swapped pseudopotential order, wrong provider or prepared input | Reject the correlation even if each individual digest is valid. |
| Change a file after snapshot verification | Analyze only the verified snapshot; a new admission must reject changed bytes. Assert no path reopen. |
| Empty QE stderr, then missing stderr | Accept the exact empty stream if otherwise valid; reject the missing role. |
| VASP XML selected, absent, added, malformed or inconsistent | Accept only the declared matching cases; no implicit discovery or fallback. |
| VASP exit zero and status `succeeded`, but captured stdout reports the negative lattice triple product | Reject as a captured provider failure, not as verified SCF nonconvergence. |
| Two distinct attempts each have a two-atom input and a correctly hashed three-atom observation | Reject each independently at admission, despite equal reported counts. |
| Different normalization version, lost diagnostic, or changed completion flag | Reject even at identical total energy. |
| Verified nonconvergence | Replay reaches the existing failed outcome; comparison cannot proceed. |
| Swap sides under the same comparison declaration, reuse one artifact, or fail only the right side | Reject; no comparison or partial difference. |
