# Plane-wave DFT SCF examples

## Campaigns

`campaigns/` contains a compact matrix for silicon's primitive cell:

| Integration | Single | K-point | Cutoff | Joint grid |
| --- | --- | --- | --- | --- |
| Quantum ESPRESSO | `qe-single.json` | `qe-kpoint.json` | `qe-cutoff.json` | `qe-grid.json` |
| VASP | `vasp-single.json` | `vasp-kpoint.json` | `vasp-cutoff.json` | `vasp-grid.json` |

Each JSON document is the canonical output of its adjacent standalone Python
example, such as `campaigns/qe_grid.py`. Single-calculation examples construct
provider-owned workflow configurations; convergence examples construct
`QePwScfConvergenceWorkflow` or `VaspPwScfConvergenceWorkflow`. Each document
owns an exact simulation reference, typed SCF state, and optional replay events.
Provider input-assembly configuration belongs to the operational runner rather
than the scientific workflow declaration. These files do not identify an
executable or carry execution authority. The authenticated base records live in
[`../../libraries/simulations`](../../libraries/simulations/README.md).

## Comparisons and structures

`comparisons/` contains the single-SCF and three convergence comparisons as
canonical typed JSON. Relative campaign paths resolve within this directory;
comparison tools parse the JSON records and do not execute Python configuration.
`structures/catalog.toml` is the exact manifest-backed structure library used by
the tools configuration.
It records the representation, schema version, byte size, SHA-256, and immutable
transfer provenance of each reviewed cell.

`structures/silicon_substitutional_defects.py` resolves the exact conventional
silicon cell, constructs its `(2, 2, 2)` pristine supercell, and declares neutral
unrelaxed Si:P and Si:B deltas at original supercell atom index `0`. The
example applies those deltas mechanically. It does not choose a scientifically
appropriate defect model, infer a relaxed structure, or authorize calculator
execution.

`replay_normalized_evidence.py` demonstrates the pure convergence replay action
against already normalized evidence. It performs no provider parsing or
calculator execution.

Use the commands described in `tools/pw_dft_scf/README.md` to load, project,
plan, replay, compare, or visualize these declarations.
