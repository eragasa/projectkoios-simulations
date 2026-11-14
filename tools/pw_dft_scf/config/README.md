# Runner configuration

`runner.json` is the canonical serialization of an immutable
`WorkflowRunnerConfiguration`. It contains nested authenticated references for
the structure and simulation catalogs plus typed QE and VASP input-assembly
configuration. Catalog byte sizes and SHA-256 values are verified before either
catalog is parsed.

Campaign JSON documents own their calculator-neutral recipe, convergence policy,
runtime policy, optional replay events, and exact simulation reference. Provider
input-assembly state remains operational runner state rather than scientific
workflow state. The runner authenticates each simulation reference against the
manifest and does not resolve profile IDs from a separate catalog.

Operator-local executable, pseudopotential, workspace, and timeout paths remain
outside these source-controlled files. Loading a campaign, structure, or
simulation record does not authorize calculator execution.
