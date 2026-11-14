# `integrations.quantumespresso.pw.nscf`

Quantum ESPRESSO `pw.x` non-self-consistent calculation components for an
explicit downstream Wannier interface.

A closed-schema TOML configuration owns the source input, structure,
calculator, pseudopotential, parent SCF output, saved-state manifest, output,
and optional reference-output paths together with exact file identities. The
loader extracts that declaration into immutable records. `QeNscfControlBlock`
inherits `ControlBlock` because it adds NSCF diagnostic fields and enforces the
NSCF calculation invariant. Named NSCF builders return the common
`QeSystemCard`, `QeElectronsCard`, `QeAtomicSpeciesCard`, and `QeKpointsCard`
types rather than nominal subclasses without additional invariants.

`QePwNscfInputPreparer(configuration=...).prepare(structure)` constructs the
specialized control block and common cards, expands the configured uniform grid
in source order, and uses `QePwInputFileAssembler` plus `PwInputWriter` to
produce deterministic native input. It returns `QeNscfPreparedInput`, which
retains the rendered input, exact declared pseudopotential filenames, parent
saved-state manifest identity, dimensions, and qualification. The prepared
value contains no unresolved second handoff contract.

`QeNscfIntegration` composes this preparation behavior with native-data
extraction while leaving workflow occurrence and execution authority external.
`QeNscfCalculationRunner` supports rendering without execution. Execution
requires a separate request flag; configuration content never grants execution
authority. Before creating the output directory, the runner verifies the exact
calculator, pseudopotential, structure, parent manifest, and every parent SCF
saved-state artifact. A successful run produces a deterministic NSCF saved-state
manifest and a `QeNscfSavedStateHandoff` for the maintained
`pw2wannier90.x` interface.

`QeNscfArtifactInspector` verifies native process files and the saved-state
manifest, then selects the sole declared QEXSD artifact for semantic parsing.
Parsed QEXSD documents continue to enter through the structural protocol in
`QeNscfDataExtractor`; this package does not duplicate semantic XML parsing.
Process completion, manifest production, and dimensional consistency do not
establish convergence or scientific validation. Multi-stage workflow
composition remains application-owned.
