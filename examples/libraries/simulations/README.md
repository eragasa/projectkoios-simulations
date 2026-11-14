# Exact simulation library

This directory retains canonical calculator-neutral simulation specifications
and their strict version-one manifest.

The initial catalog contains the reviewed silicon primitive-cell SCF bases used
by the repository workflow tools:

- `Si.PrimitiveUnitCell.QE.SCF.Single`;
- `Si.PrimitiveUnitCell.QE.SCF.ConvergenceBase`; and
- `Si.PrimitiveUnitCell.VASP.SCF.Single`.

The QE records deliberately differ in wavefunction cutoff. The VASP record is a
separate scientific specification because its occupation and electronic
convergence controls differ from the QE records. Each specification embeds the
complete exact structure record and pseudopotential identity.

The catalog also contains zero-pressure relaxation bases for local Si, B, and P
reference phases:

- `Si.ConventionalUnitCell.QE.Relaxation.ReferenceBase`;
- `materials-project.mp-160.primitive.QE.Relaxation.ReferenceBase`; and
- `materials-project.mp-568348.primitive.QE.Relaxation.ReferenceBase`.

They use exact SSSP 1.3.0 PBE precision-set pseudopotentials, the common maximum
recommended cutoff of 55 Ry (748.31312176467 eV), fixed occupations, and explicit
starting meshes of 6×6×6, 8×8×8, and 4×4×2. Silicon preserves cubic shape with
volume-only relaxation; the external B and P phases allow unrestricted lattice
vectors. These are reviewable starting specifications, not cutoff, k-point,
relaxation, or scientific-acceptance evidence.

## Pseudopotential identity and collection membership

The relaxation examples select the precision-set boron file
`B_pbe_v1.01.uspp.F.UPF`, not the efficiency-set file
`b_pbe_v1.4.uspp.F.UPF`. These files have equal byte sizes but different SHA-256
identities. The selected boron file declares non-relativistic generation; the
selected silicon and phosphorus files declare scalar-relativistic generation.
A collection-wide relativity label must not replace these artifact declarations.

The exact silicon and phosphorus artifacts occur in both the efficiency and
precision sets. Their byte identities alone therefore do not identify a unique
collection membership. The precision metadata recommends wavefunction cutoffs
of 55, 30, and 30 Ry for B, Si, and P respectively; the common 55 Ry starting
value above is a source-table choice, not a convergence result. These table
recommendations are distinct from cutoff hints embedded in native files.

These SSSP 1.3.0 examples do not select PseudoDojo, establish admission to an
external source-entry catalog, or supersede a consumer's accepted scientific
specification. A consumer requiring cataloged content-addressed artifacts and
reviewed set membership must establish those separately. No scientific branch,
collection, cutoff, or native format is substituted by deployment resolution.

## Catalog identity

`catalog.toml` has exact identity:

- byte size: `3175`;
- SHA-256: `8fd5a09fc6bf0fe0b17e565d657e4be350f2fe804bd4b3bcb1f43365c5d976d1`.

Loading or resolving these records does not locate an executable, authorize a
calculator, or execute a simulation. Machine-local pseudopotential deployment
is resolved separately by `PseudopotentialLibrary` at the input-consumption or
execution boundary.
