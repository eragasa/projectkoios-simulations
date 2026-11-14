# Plane-wave DFT relaxation workflow schematics

## Composition flow

```text
campaign ID + integration ID + neutral relaxation request
                             |
                             v
                  integration registry lookup
                             |
                             v
                    input preparer
                             |
                             v
        prepared input + rendered filenames + external inputs
                             |
                             v
         separate-explicit-external-authority-required
```

## Intended workflow shape

```text
campaign -> preparation_action -> input_prepared
                                   |
                                   v
                       external_authority_required
                                   |
                                   v
                           terminal_outcome
```

This diagram is a name-level workflow-shape declaration, not an executable
Petri net: it does not encode arcs, guards, or token expressions. Any future
canonical CPN requires a separately reviewed WORKFLOWS contract and runtime.

## Authority boundary

```text
PwDftRelaxationComposer ----> deterministic preparation and handoff
              |
              X----> calculator process, scheduler, or reusable authority
```

The cleaned `qe_preparation.py` example follows the first edge only. Its
historical `execute_relaxation.py` source name remains in provenance, not in the
current example surface.

## Dependency direction

```text
QE example composition -> public QE relaxation integration
            |                         |
            v                         v
pw_dft_relaxation workflow -> protected neutral relaxation contracts
```

The production workflow capability does not import the QE example or outward
integration.
