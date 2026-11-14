# `PseudopotentialLibrary`

`PseudopotentialLibrary` resolves one caller-selected `DftPwPseudopotential` identity to an exact local file. It performs deployment resolution only: it does not choose a pseudopotential by element, rank collection members, apply recommended cutoffs, or authorize calculator execution.

## Construction contract

`PseudopotentialLibrary(root)` requires an existing absolute directory. The root must be a real directory rather than a symbolic link. Invalid path types raise `TypeError`; relative, missing, non-directory, or symlink roots raise `ValueError`.

The explicit root limits all searches. Resolution does not traverse symbolic-link directories. A same-named file link is accepted only when its strict target remains beneath the root, so an external target cannot satisfy a declaration.

## `resolve(required)`

`required` must be an exact `DftPwPseudopotential`. Its complete scientific parameterization and artifact fields have already been selected by the caller. Resolution searches beneath the root for the declared basename and verifies:

1. the candidate basename equals `required.filename`;
2. its strict target is a regular file beneath the root;
3. its byte size equals `required.byte_size`; and
4. its SHA-256 equals `required.sha256`.

The method returns the verified machine-local `Path`. Provider code may bind that path with `QePwPseudopotential.at_path()` or `VaspPwPseudopotential.at_path()`. The path is deployment state and is not added to portable scientific serialization.

If multiple exact copies exist, deterministic path ordering selects the first byte-identical copy. This does not choose between different scientific declarations or establish a unique collection membership.

This resolver does not read a source-entry catalog or set manifests. Consumers requiring catalog admission or reviewed membership must establish those separately; a verified local path is not evidence that either requirement has been met.

### Resolution failures

| Condition | Failure |
|---|---|
| `required` is not a `DftPwPseudopotential` | `TypeError` |
| No declared basename exists beneath the root | `PseudopotentialNotFoundError` |
| Same-named files exist but none match exact bytes | `PseudopotentialIntegrityError` |
| The root becomes unavailable after construction | `PseudopotentialNotFoundError` |

No fallback or partial match is accepted. A matching filename alone is insufficient.

## Example

```python
required = DftPwPseudopotential.from_dict(payload)
path = library.resolve(required)
deployed = QePwPseudopotential.from_dict(required.to_dict()).at_path(path)
```

The resulting `deployed` value has verified local state, but its `to_dict()` mapping remains the same portable declaration as `required`. Resolution establishes byte identity only; it does not establish convergence, transferability, suitability, or scientific acceptance.
