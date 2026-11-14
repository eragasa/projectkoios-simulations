# Plane-wave DFT SCF repository tools

These repository-local commands operate on reviewed campaign declarations. They
are not included in the wheel and never start QE or VASP.

| Module | Operation |
| --- | --- |
| `render_inputs.py` | Render deterministic QE or VASP input files |
| `replay.py` | Drive the local SCF Petri net with a declared retained artifact |
| `plan.py` | Expand a convergence recipe into ordered coordinates |
| `compare_single.py` | Compare two declared successful SCF artifacts |
| `compare_convergence.py` | Compare normalized convergence evidence |
| `plot_structure.py` | Write a standalone Plotly structure visualization |

`comparison_configuration.py` owns typed comparison records;
`configuration.py`, `environment.py`, and `structure_repository.py` implement
shared bounded loading. `config/runner.json` pins the authenticated simulation
manifest and the exact provenance-bearing structure manifest. Campaign JSON
owns the typed recipe, policy, runtime, and replay state. The canonical runner
configuration owns provider-native input-assembly state. Comparison JSON owns
typed campaign references, comparison identity, convergence kind, and explicit
single-SCF energy-alignment declarations; comparison tools contain no TOML
configuration parser.
The adapter delegates exact simulation and structure integrity checks to the
protected `SimulationLibrary` and `StructureLibrary` contracts instead of
reconstructing neutral scientific specifications.

Install the `cpn` extra for local Petri-net replay and the `visualization` extra
for structure plotting. Calculator execution always requires a separate
explicitly authorized owner.
