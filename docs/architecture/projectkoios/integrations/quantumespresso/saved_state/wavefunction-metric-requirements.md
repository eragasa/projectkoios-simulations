# QE saved wavefunctions and the ultrasoft overlap

**Status:** The [point decoder](../wavefunction/index.md) implements a bounded
profile. The [supplied-factor method](../ultrasoft/index.md) checks positivity
and compares full and correction responses on synthetic controls. It does not
supply a native reference, QE factors or a qualified physical overlap action.

A consumer needs two separately verifiable results at one saved point: the
complex coefficients in file order, and the action of the physical overlap on
arbitrary columns in that same basis. File identity does not establish the
first. Even exact orthonormality of the saved bands does not establish the
second outside their span.

## Ownership and scope

At `841f5e34afd0a83c9a63da10c41a9d513c1caa80` the [manifest verifier](QeSavedStateManifestVerifier/index.md)
checks selected files and returns paths. The [QEXSD parser](../qexsd/index.md)
preserves native values and order; `QexsdDocument` does not expose per-point
`npw` or the spin flags required below. The [pseudopotential record](../pseudopotential/index.md)
identifies a file, not a set of evaluated projectors.

Keep native decoding, source correlation and any QE-backed metric adapter in the
[outward integration](../index.md). Do not change calculator-neutral records,
introduce a workflow dependency or put application-specific point selections,
symmetry operations, orbital labels, rank thresholds or scientific acceptance
in this provider. No file discovery, calculator launch, restart or fallback to a
different state is part of reading evidence. Producing a new reference with QE
would require a separate design, review and explicit execution authorization.

Bound the first profile to PWSCF 7.5 NSCF, QEXSD `25.05.21`, unpolarized scalar
states without spin-orbit coupling, full complex `wfcN.dat` files and the
reciprocal-space ultrasoft path. A point at Γ can use full complex storage;
`gamma_only` is a storage flag, not a test of the point's coordinates. Reject
spin-separated or spinor data, Γ-only packing, HDF5 and other layouts as
unsupported. No claim of portability across builds follows from the QE version.

## 1. Decode and correlate one point

- Require an independently identified saved-state manifest, declared root,
  explicit one-based point index and bounded artifact sizes. Use the existing
  verification policy for regular files and paths. Bind the XML, wavefunction
  and species UPFs to the same occurrence. Check size and SHA-256 of the exact
  bytes consumed, including after any reopen. A verified path is not immutable.
- Obtain `output/band_structure/ks_energies/npw` in source order and the
  `lsda`, `noncolin` and `spinorbit` flags from the same authenticated QEXSD
  bytes. Require exactly one positive count per point and explicit false flags.
  Qualify this extraction separately; do not infer missing values from the
  binary file or change the provenance-bound parser silently.
- Retain both the native point number and the XML sequence position. Require
  agreement of the selected artifact role, `wfcN.dat` suffix, `ik` and XML
  position. Check `nbnd` against the XML band count. Never sort points, Miller
  rows or bands, conjugate coefficients, fix phases or rotate degenerate bands.

For this proposed ABI only, read little-endian sequential Fortran records. Each
payload has matching positive signed 32-bit byte counts before and after it.
Integers and the logical flag occupy four bytes; reals are IEEE binary64;
complex numbers are consecutive real then imaginary parts. Reject continued
records. For $n=\mathtt{igwx}$ and $b=\mathtt{nbnd}$ require:

| Record | Payload in file order | Payload bytes |
|---|---|---:|
| 1 | `ik`, three `xk` reals, `ispin=1`, `gamma_only=0`, real `scalef=1` | 44 |
| 2 | `ngw`, `igwx`, `npol=1`, `nbnd` | 16 |
| 3 | three consecutive reciprocal vectors `b1`, `b2`, `b3` | 72 |
| 4 | one signed Miller triple per row | $12n$ |
| 5 through $4+b$ | one vector of $n$ complex coefficients per band | $16n$ each |

Require positive dimensions, $n=\mathtt{npw}$ for this profile, unique triples,
finite numeric data and a nonzero vector per band. Retain `ngw`; **do not use
it as the packed length**. Before allocating, check products, record bounds,
configured row, band and memory limits and the exact byte count
$132+12n+16nb+8(4+b)$. Reject short reads, mismatched markers and trailing bytes.
No padding repair, unit rescaling of coefficients or normalization is allowed.

Return the ordered integer triples, dimensionless coefficient matrix
$\Psi\in\mathbb C^{n\times b}$ and native headers. In Cartesian inverse bohr,
$k=\mathtt{xk}$ and $B=[b_1\ b_2\ b_3]$ give row wavevector $k+Bm$ for Miller
column $m$. Compare against XML point and reciprocal coefficients scaled by
$2\pi/\mathrm{alat}$ with `alat` in bohr. Preserve the raw XML values, conversion,
component residuals and independently justified serialization and arithmetic
bounds. Do not round to an ideal mesh. Distinguish agreement of coordinates
from verification of the file's complex gauge.

## 2. Supply an overlap action, not a fitted Gram matrix

A decoder may succeed while the metric remains **unavailable**. Require a
separately identified QE action or a qualified export of QE's factors, tied to
the exact point, ordered basis, executed cell, sites, species, UPFs and build.
For finite complex128 probes $X\in\mathbb C^{n\times p}$, $p>0$, return the
dimensionless action in input row and column order:

$$
S X = X + \sum_a \beta_a Q_a(\beta_a^\dagger X).
$$

Here $a$ indexes atoms, $\beta_a$ contains the site's plane-wave projector
columns and $Q_a$ is the Hermitian zero-transfer augmentation matrix in **the
same channel order**. The operator is dimensionless. Do not treat individual
radial UPF entries as complete columns or substitute a raw `PP_Q` array for
QE's expanded `qq_at`. For an initial scalar USPP profile specify UPF 2.0.1,
`q_with_l=T`, `nqf=0`, no PAW, and require all radial, angular and site indices,
including repeated angular momenta. Record the harmonic convention, $(-i)^l$,
site phases, volume normalization, radial interpolation and zero-transfer
construction. Bind the mapping from QE's internal order and any distributed
layout to the saved Miller order; a matching row count is insufficient.

For a reference action, refresh the beta overlaps for **each** probe block
before applying `s_psi`; never reuse overlaps for the saved eigenvectors on
other columns. No dense $n\times n$ export is required. A table of results on
fixed probes qualifies only those probes, not an arbitrary action. Without a
qualified source, report the missing evidence; never substitute $I$, fit $S$
to $\Psi$, or generate replacement projectors in consumer code.

## 3. Qualification evidence

Freeze reference identities, precision, norms, error sources and decision
bounds before comparing. Keep the following checks separate:

| Subject | Independent check and required failure controls |
|---|---|
| Record layout | Hand-specified bytes with unequal `ngw` and `igwx`, nonsymmetric axes, signed unsorted triples and distinct complex entries in two bands. For $n=3,b=2$ require 312 bytes. Reject malformed lengths, overflow, duplicate labels, nonfinite data and unsupported flags. |
| Association | Vary the occurrence, point, XML count, basis order and UPF independently. Reject stale or exchanged payloads even when shapes agree. Compare complex entries with an independently decoded, same-byte reference, not another diagonalization or just eigenvalues. |
| Factor application | Use an analytical complex control and multiple probe columns. Detect loss of conjugation, stale overlaps, wrong atom offsets and mismatched channel permutations. A consistent simultaneous relabeling must leave the action invariant. |
| Physical action | Compare against an independently obtained QE action on saved bands **and** complex probes outside their span with resolved augmentation. Include nonzero momentum, inequivalent site phases and repeated radial channels. Distinguish the provider under test from the reference; replaying the same routine twice is not independent verification. |
| Basis correlation | With a declared permutation $P$, check $S' (P X)=P(S X)$ for consistently reordered evidence; reject an uncorrelated reorder. Test a complex band rotation $V$ by $S(\Psi V)=(S\Psi)V$. Do not use this freedom to repair a failed native comparison. |

For example, take one synthetic column $\beta=(1,i)^T$, $Q=[1/2]$. Then
$S e_1=(3/2,i/2)^T$, $S e_2=(-i/2,3/2)^T$ and the eigenvalues are 1 and 2.
This checks algebra, not QE normalization. For native evidence report absolute
and scale-aware action residuals, including the residual on $(S-I)X$ separately
so a large identity term cannot mask a missing augmentation. Report Hermiticity,
a positive lower bound on $\lambda_{\min}(S)$ and the separate defect
$\|\Psi^\dagger S\Psi-I\|_F$. For exported factors one can bound positivity
on the combined projector span and use identity on its orthogonal complement,
accounting for unresolved directions and factor errors. Passing a finite set of
probe comparisons alone does not prove positivity on the entire basis.

Bind each result to source sizes and digests, profile, point, ordered basis,
provider revision, reference build and probe identities. Use immutable records
and detached data; do not return mutable aliases. Require exact built-in integer
counts (not booleans or numeric strings), bounded finite complex inputs and
explicit rejection of nonfinite results or arithmetic overflow. Distinguish
unsupported profile, malformed records, failed association, unavailable metric
and inconclusive numerical checks. Never return partial bands as a complete
point. Keep large arrays external; retain compact checks and failed comparisons.
A consumer must still establish its own operator covariance, subspace closure
and scientific interpretation.

## Reference source locations

QE 7.5 source locations for review, not proof of the producing binary:

- `PW/src/pw_restart_new.f90:990–1031` and `Modules/io_base.f90:78–186`:
  scaling, index maps and non-HDF5 record order.
- `PW/src/init_us_2.f90:49–63` and `upflib/init_us_2_acc.f90:94–159`:
  reciprocal projectors and site/channel order.
- `upflib/init_us_1.f90:239–245` and `upflib/qvan2.f90:170–210`:
  zero-transfer augmentation and atom assignment.
- `PW/src/h_psi.f90:231–233` and `PW/src/s_psi.f90:239–304`:
  beta overlaps and the complex scalar overlap action.
