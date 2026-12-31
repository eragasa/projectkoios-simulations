# `projectkoios.integrations.quantumespresso`

Quantum ESPRESSO-specific specializations of calculator-neutral simulation
records. [`qexsd`](qexsd/index.md) owns mechanically faithful native QEXSD
source records and bounded parsing. [`pw`](pw/index.md) owns behavior specific
to `pw.x`, including its single [`inputfile`](pw/inputfile/index.md) component
vocabulary.
[`outputs`](outputs/index.md) retains only the implemented captured-stream
contracts shared by current `pw.x` modes. [`pw.execution`](pw/execution/index.md)
resolves exact repository pseudopotentials, stages verified inputs, and executes
`pw.x` with durable failure records. [`pw.nscf`](pw/nscf/index.md) extracts a
closed TOML declaration into inherited QE input cards, verifies and stages a
parent SCF state, executes only with separate authorization, and emits a typed
saved-state handoff for `pw2wannier90.x`.
[`saved_state`](saved_state/index.md) verifies selected artifact identities.
[`wavefunction`](wavefunction/index.md) decodes one full-complex NSCF point
under a bounded profile tested with synthetic data. It does not provide a
physical overlap action.
[`ultrasoft`](ultrasoft/index.md) applies supplied overlap factors and
compares probe responses under a synthetic normalization. It does not
construct or authenticate native QE factors.
[`pw2wannier90`](pw2wannier90/index.md) owns native converter configuration,
projection, execution effects, streams, and route-specific artifact inspection;
its planned artifact closure keeps ordinary AMN/MMN localization distinct from
explicit optional UNK-producing routes.
[`pw.bands`](pw/bands/index.md) projects branched reciprocal paths and extracts
full-precision QEXSD spectra into calculator-neutral diagram records without
using `bands.x` or plotting files.
[`epw`](epw/index.md) renders explicit
`&inputepw` assignments, stages identity-bound parent artifacts, invokes
`epw.x` only with explicit authorization, and inspects declared native evidence
without applying scientific acceptance policy.

The package binds represented data to Quantum ESPRESSO formats without selecting
scientific settings, accessing undeclared external files, or implicitly
executing calculator processes. The
[execution-evidence boundary qualification](../../../../provenance/quantumespresso-execution-evidence-boundary.md)
maps the reusable execution-evidence boundary, identifies current partial
owners, and separates missing provider capability from consumer Workflow
correlation.

## Extraction boundary

The integration uses calculator-neutral simulation ports and records, PhysKit
quantities and the typed arrays and validators from `projectkoios.numerics`
in Project Koios Optimization. It does not import application packages or
workflow implementations. It owns native QEXSD parsing but not KSD-specific
Kohn–Sham semantic construction, scientific interpretation, or campaign policy.
These dependency directions allow the complete provider package to move without
moving workflow orchestration with it.
