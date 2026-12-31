# QE 7.5 reference preflight for the scalar ultrasoft overlap

**Stop before build or execution.** This is a proposed comparison, not a
runner, a qualified reference or permission to use any saved state. No
reference executable, observation interface or numerical acceptance budget
is approved here. The [execution boundary](../../../../../local-execution.md)
and the [wavefunction and metric requirements](wavefunction-metric-requirements.md)
apply independently of any test marker or local installation.

## What would be compared?

Given a particular saved point, can an application of exported factors in
saved Miller order reproduce QE's own full response $Y=SX$ and the separate
augmentation $C=(S-I)X$ on the same complex probes $X$? The proposed
reference is a **new, separately reviewed, QE-linked postprocessing driver**
using the PWSCF routines below. Neither an ordinary `projwfc.x` report nor a
`pw2wannier90.x` symmetry file supplies these observations. Do not start a new
SCF, NSCF, localization or symmetry calculation to obtain them.

Use one CPU process, one pool, one band group, one thread and the scalar
reciprocal-space path only. Require collected full-complex PWSCF 7.5 NSCF
files, no spin polarization, spinors, SOC, PAW, real-space projectors or
real-space augmentation. Require the declared scalar UPF 2.0.1 ultrasoft
profile (`q_with_l=T`, `nqf=0`) for every species. A point at zero momentum
does not authorize `gamma_only` storage. Stop on a different profile, not an
automatic switch of driver, approximation or input.

## Before supplying a state

1. **Bind the reference.** Record source revision and tree, patches, dependency
   and submodule identities, compiler and flags, binary precision, math and FFT
   libraries, linkage, parallel settings, driver and executable digests. Check
   licensing before sharing any instrumented source, executable, pseudopotential
   or state. The source reviewed below is not proof of the historical build.
2. **Bind the occurrence.** Require the owner's explicit point list, saved-state
   manifest bytes and independently supplied digest, original producer/input
   identities and current location mapping. Verify every selected regular
   artifact, including XML, density, UPFs and wavefunctions. Preserve the
   original cell, atom order, cutoffs, grids, momentum coordinates and flags.
   Verify the [decoder](../wavefunction/index.md) output against independently
   decoded bytes before using its labels or coefficients as a comparator.
3. **Isolate effects.** An authorized attempt would use fresh private scratch
   containing a verified copy of the declared `prefix.save`, with no links to
   retained data. Keep temporary paths and output outside that copy. Verify
   resolved UPF paths and hashes; deny access to the historical `pseudo_dir`
   fallback and any undeclared files. Do not rewrite the source XML. Recheck
   input bytes and report unexpected writes or reads even on failure.
4. **Freeze the comparison first.** Specify probe bytes or exact construction,
   block order, tolerances with units and derivation, stop rules, record layout,
   resource limits and evidence retention before viewing native responses.
   No observed residual may be used to choose its own acceptance threshold.

## Source review and required observations

Source anchors are relative to Quantum ESPRESSO tag `qe-7.5`, commit
`770a0b2d12928a67048e2f3da8d10d057e52179e`, tree
`e2c55ea04948ceb057b2eb6b040c35d083727c02`. They identify a proposed route,
not a tested calling sequence.

| Boundary | Source anchors | Required evidence or stop |
|---|---|---|
| Restart initialization | `PP/src/projwfc.f90:135–139`, `PW/src/read_file_new.f90:158–217,296–378,402–417` | The `read_file_new` argument is input/output: request wavefunction setup and require collected status on return. It does not load the columns. Initialization reads the density, initializes projectors and also builds potential data; this is calculator execution, not a passive file parse. |
| Density and species | `PW/src/io_rho_xml.f90:139–180`, `PW/src/pw_restart_new.f90:1264–1268`, `Modules/read_pseudo.f90:92–115` | Check actual opened density and UPFs. `readpp` can try the original pseudopotential directory if the restart copy is unavailable. Missing staged inputs stop the attempt. |
| Packed order | `PW/src/allocate_wfc.f90:33–44`, `PW/src/pw_restart_new.f90:1529–1607`, `Modules/io_base.f90:103–186` | The restart path recomputes plane-wave indices. `read_collected_wfc` reads but discards the file Miller array. Loading without error is not an order check. |
| Expanded channels | `upflib/init_us_1.f90:107–155,239–245`, `upflib/qvan2.f90:170–210` | Export `ityp`, `nh`, `ofsbeta`, `indv`, `nhtol`, `nhtolm` and the active `qq_at` blocks. The augmentation uses **zero transfer**, including at nonzero wavevector. A raw radial `PP_Q` table is not this block. |
| Projectors | `PW/src/init_us_2.f90:16–63`, `upflib/init_us_2_acc.f90:90–159` | Refresh `vkb` at each point. Bind the actual angular convention, interpolation, volume, site phase and $(-i)^l$ factor. Do not apply an additional phase on export. |
| Probe contraction | `PP/src/projwfc.f90:895–913`, `Modules/becmod.f90:138–173,431–487,692–730` | Use the global `becp` of the correct block width. Refresh `calbec` with the **current** probes immediately before every `s_psi` call, including repeats. Record active row count separately from leading dimension. |
| Overlap action | `PW/src/s_psi.f90:10–39,115–170,239–304` | Require `okvan`, positive `nkb` and the reciprocal complex `s_psi_k` branch. Reject an early identity return. Exercise both single-column and multiple-column paths. |

### Correlate rows and channels before subtracting anything

Record the global one-based point index, actual $k$, reciprocal axes in inverse
bohr and native `npw=ngk(ik)`. In the proposed serial run, require `npw` to
match QEXSD `npw` and file `igwx`. Neither `ngw` nor the workspace stride
`npwx` is a packed length. Form an explicit bijection $P$ from ordered file
triples to the active QE triples `mill(:,igk_k(i,ik))`. Reject duplicates,
missing or excess rows. Use zero padding only outside the active workspace.
Require the QE-loaded bands, mapped back by $P^\dagger$, to agree entry by
entry with the saved coefficients, including complex phase. Do not fit a
unitary inside degenerate bands or substitute a newly diagonalized frame.

Apply QE to $PX$ and map its outputs and projector columns back by
$P^\dagger$. Map each source atom $a$ and local channel $i$ to native column
`ofsbeta(a)+i`; verify a disjoint, exhaustive partition of `1:nkb` and that
both axes of the site's `qq_at` use the same channel order. Retain repeated
radial channels separately and require inequivalent site phases at the nonzero
point. Verify the normalization linking the native factors to the comparison's
dimensionless convention before import. For example, record any invertible
channel rescaling $B'=BD$ together with $Q'=D^{-1}Q(D^{-1})^\dagger$; a
change to one factor alone generally changes the operator. Prefer unchanged
native values. Never symmetrize or renormalize a failed import.

Keep the raw QE observations in native order with their own integer triples.
The reference reader must construct its mapping independently of the factor
exporter. Bind each block to both source and build digests, the ordered point,
row, channel and probe identities, shape, numeric representation, byte order,
traversal order, byte count and payload digest. Require lossless round trips
for real and imaginary components before any declared unit conversion.

### Two outputs require two observations

QE first copies $X$ into the output, forms the site-weighted amplitudes in
`ps`, then **adds** the final projector product by BLAS with accumulation
coefficient one. The stock call gives $Y$, not a separate $C$. In particular,
subtracting $X$ from the rounded $Y$ can erase an entire small correction.

- **Full reference:** use unchanged QE `s_psi` on each declared probe block.
- **Correction observation:** a candidate, not yet implemented, is a separately
  reviewed instrumented build that also sends the same final product with
  the actual `ps` and `vkb` to a distinct zero-initialized destination with
  accumulation coefficient zero. Keep the original update intact. Compare
  the instrumented full response bitwise to the unmodified build under the
  frozen serial settings. Reject any perturbation or reuse of stale `becp`.
- **Candidate:** independently apply the exported site factors in saved order.
  Do not derive its factors from the response or use the candidate to fill
  missing reference columns. Without an independently recorded correction,
  report full-action evidence only and stop joint qualification.

The extra product is a separate rounded observation, not an exact copy of a
hidden addend. Both QE outputs share initialization and projection machinery;
the factor comparison tests transfer, ordering and application, not the
physical accuracy of QE's projector generation. Account for different BLAS
rounding even when $Y$ and $C$ are mutually consistent.

## Bounded first comparison

Propose one full-complex zone-center point and one nonzero point chosen by
the consumer. At each point use this order in **both** builds:

1. All saved bands as a block, without rephasing or renormalization.
2. The first coordinate vector $e_1$, then the complex pair
   $(e_1+i e_n, e_2-i e_{n-1})$, then $e_1$ again. Require $n\geq4$ and
   match the repeated response. These probes exercise both BLAS branches.
3. All $n$ coordinate vectors in file order in blocks of 16, with the last
   block unpadded in column count. This covers directions outside the band
   span. Require resolved augmentation on independently checked out-of-span
   probes; a small saved-band Gram defect alone cannot establish this.

To isolate that last test, let $F$ be a numerically resolved Euclidean
orthonormal basis for the saved coefficient span and $C_{\rm all}$ the
correction columns from step 3. For each complex probe $x$ in step 2 require
resolved $z=(I-FF^\dagger)x$, $C_{\rm all}z$ and direct correction on $x$.
Compare that direct observation with $C_{\rm all}x$. Include the error in
the span projector and all contractions. This is a test of probe coverage,
not a substitution of Euclidean for physical orthonormality. If unresolved,
do not infer that the augmentation vanishes outside the band span.

For example, with 1,243 and 1,272 rows, 20 bands and two atoms each with
radial angular momenta $(0,0,1,1,2,2)$, there are 18 expanded channels per
atom, not six. This is a **sizing example**, not an input selection. Per
build it gives 166 calls and 2,563 probe columns across both points. Two
complex128 output streams total 103,148,576 bytes before framing; a further
full stream for the stock comparison adds 51,574,288 bytes. Packed complex
projectors total 1,448,640 bytes; full real binary64 site blocks at both
points add 10,368 bytes. Stream blocks, hash them and keep large data in
private scratch. These figures exclude the restart copy, QE workspaces,
build products and logs. Peak memory, disk quota and runtime remain unknown.

## What a future result would have to establish

- Freeze separate absolute and relative Frobenius budgets for the full and
  correction blocks. Report absolute errors and reference norms even at zero;
  relative errors at zero are undefined. Include a distinct consistency check
  on $Y-(X+C)$, with the rounding of the addition accounted for. Require all
  values finite. Do not scale a correction tolerance by the full action.
  For a block let $[d_-,d_+]$ enclose the error norm and $[r_-,r_+]$ the
  reference norm. With frozen absolute allowance $a$ and relative coefficient
  $b$, accept this check only if $d_+\le a+b r_-$; reject if $d_->a+b r_+$;
  otherwise stop as unresolved. Require nonnegative allowances and separately
  resolved nonzero correction for the designated sensitive probes.
- Separate input and mapping uncertainty, factor representation, arithmetic
  and reference error. For example, if $b=\|\beta\|_2$, $q=\|Q\|_2$ and
  absolute factor errors are bounded by $u,v$ respectively, a site contributes
  at most $(2bu+u^2)q+(b+u)^2v$ to operator error by expansion and
  submultiplicativity. Sum site contributions, then multiply by the probe norm
  for an action bound. This does not include arithmetic or reference error.
- Check Hermiticity, a positive whole-basis lower bound after uncertainty,
  saved-band $\|\Psi^\dagger S\Psi-I\|_F$ and the distinct action residuals.
  The Frobenius norm of the complete coordinate-column error bounds its
  spectral norm; accumulate squared block errors without double counting
  saved bands or repeats. Include reference and rounding errors before using
  that bound to transfer positivity. An inconclusive sufficient bound does
  not imply a physically indefinite operator.
- Require consistent row and channel relabeling to preserve the action and
  directly check a declared complex rotation of the saved bands against the
  rotated responses. These are additional controls, not included in the
  two-build sizing example. A permutation of identical terms need not change
  the sum; use distinguishable controls or reject by binding, not by magnitude.
- Require negative controls for a swapped point, an unpaired row or channel
  permutation, wrong atom offset, stale probe amplitudes and omitted
  augmentation. Keep all failures and the identity of every attempted build.
  Retain compact source and output digests, conventions, settings, residuals
  and an independent comparison record. A pass would pertain only to those
  bound points and builds, not to a symmetry representation or a material.

**Not ready to execute.** A separate decision must name and approve the driver,
observation changes, build and input identities, probe and evidence formats,
independent comparator, numerical budgets, resource limits and actual command.
A successful software test, an available executable or this preflight alone
is not execution authority.
