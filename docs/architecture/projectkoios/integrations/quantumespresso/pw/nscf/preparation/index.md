# QE NSCF input preparation

`QePwNscfInputPreparer(configuration=...)` prepares deterministic QE NSCF input
for an exact `StructureResolution`. The resulting `QeNscfPreparedInput` retains
the parent saved-state manifest identity, explicit band count, source-ordered
full k-point list, native cards, rendered input file, and required
pseudopotential basenames.

Preparation performs no filesystem staging or calculator execution.

## Documents

- [`QePwNscfInputPreparer`](QePwNscfInputPreparer/)
- [`QeNscfPreparedInput`](QeNscfPreparedInput/)
- [`QeNscfRenderedInput`](QeNscfRenderedInput/)
