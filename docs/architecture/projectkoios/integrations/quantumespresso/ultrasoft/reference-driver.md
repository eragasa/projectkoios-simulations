# Proposed QE 7.5 overlap reference driver

**Design only. No driver, build, run, state selection or evidence admission.**
The [reference preflight](../saved_state/ultrasoft-reference-preflight.md)
remains binding. The proposed driver asks whether the [supplied-factor
method](index.md) reproduces the action of a particular QE build in the
ordered basis of a saved point. It does not test whether that build reproduces
the historical producer's projectors or whether the electronic states have a
particular symmetry. See the [numerical budgets](reference-budgets.md) for
what could and could not pass.

## Separate the reference, candidate and comparison

Keep the proposed QE-linked program outside the Python distribution, in an
isolated build with its own source, patch and license review. Do not ship a
modified QE source file or a linked binary here. Simulations would own the
native observations, typed imports and comparison in the outward QE
integration. Neither a workflow nor the calculator-neutral core handles these
files. The consumer owns state selection and scientific interpretation.

1. **Reference.** Run the same proposed driver twice in separate processes
   with independent scratch copies. Build A links unchanged QE; build B
   differs only by the correction observation below. The driver accepts no
   candidate factors, candidate row map, expected responses or fitted phases.
2. **Candidate.** Use the [decoder](../wavefunction/index.md) and import A's
   active projector and augmentation entries in saved order. Apply
   `QeUltrasoftOverlap` afresh to each planned input. Seal the candidate
   outputs before reading the reference responses. No fallback if the
   constructor cannot establish positivity.
3. **Adjudication.** A separate reader starts from authenticated file bytes,
   the frozen plan and native-order observations, not the decoder's arrays,
   the exporter's permutation or the candidate's amplitudes. It reconstructs
   the inputs, checks both mappings and encloses the represented action by
   independent scalar arithmetic. Use neither QE BLAS calls nor the supplied-
   factor implementation as its numerical oracle. This is independent
   verification of transfer and arithmetic, **not** independent generation of
   the physical factors. All three paths ultimately depend on QE.

### Freeze the request before observation

Require the preflight's profile, additionally restricted to a non-MPI CPU
build without HDF5 or accelerator dispatch, one thread including BLAS, little-
endian binary64, and two selected points in one occurrence. Require 20 bands,
$20<n\le2048$ active rows per selected point, two ultrasoft atoms with 18
expanded channels each, and distinct site phases at the nonzero point. These
are proposed limits on a first test, not data inferred from filenames. The
full restart may allocate for many other points: bound total point count,
`npwx`, FFT grids, paths, memory, scratch and wall time separately **before**
startup. A mismatch stops the attempt, not a reason to truncate an array.

Freeze a versioned, closed request: occurrence and saved-state manifest
identities, selected global one-based point numbers in order, intended zero
and nonzero momenta, expected profiles and dimensions, coordinate enclosure,
probe schedule, build A/B and reader identities, budget revision, quotas and
output inventory. Include exact source, patch, binary, linkage and runtime
identities and hashes of all inputs. Reject missing, duplicate, ambiguous or
unknown fields. Authorization is a separate operator decision at the
[execution boundary](../../../../../local-execution.md), never a request field.

## Proposed native sequence

Source anchors below use the same QE commit as the preflight,
`770a0b2d12928a67048e2f3da8d10d057e52179e`. These are design constraints,
not a verified executable recipe.

1. **Initialize once per process.** Follow `PP/src/projwfc.f90:61–63,101–114,138`:
   start the QE environment, supply the exact staged prefix and scratch root,
   and request wavefunction setup with `read_file_new`. Do not inherit its
   example path defaults. Enforce the staged-only input policy independently
   of QE's fallback logic. Inspect actual opens, collected status, cell,
   sites, species, cutoffs, grids, flags, dimensions and table settings.
   Initialization is already a calculator occurrence.
2. **Bind each point before applying anything.** Record `ngk`, `npwx`,
   `igk_k`, `ig_l2g(igk_k)`, `mill(:,igk_k)`, `xk` and `bg` in units of
   `tpiba` ($2\pi/\mathrm{alat}$ in inverse bohr), `tau` in units of `alat`,
   and `omega` in cubic bohr. Record `alat` in bohr. Verify both row checks
   below against independently read file labels, not a supplied row map. Use
   `read_collected_wfc` for the saved columns, not the optional ACE path.
   Recheck the spin and storage profile after the read. The binary reader can
   zero-fill a short support and skip extra bands (`Modules/io_base.f90:297–331,345–393`);
   require exact header counts **before** loading. An open status is not a
   record or basis check.
3. **Capture the actual factors.** Call `init_us_2` for this point. Export the
   active rows of `vkb` and both full active axes of real `qq_at` per atom,
   without padding or triangular packing. Preserve native column order and
   `ityp`, `nh`, `ofsbeta`, `indv`, `nhtol`, `nhtolm`. Independently expand
   each declared radial projector in QE harmonic order and check the maps,
   including repeated angular momenta and the species-major atom offsets.
   Require bitwise agreement of factors between A and B; do not average them.
4. **Apply each block.** Use distinct input and output buffers of leading
   dimension `npwx`, active count `n`, actual width `m` and zero inactive
   input rows. Allocate global `becp` for `(nkb,m)`; call `calbec` on this
   input immediately before `s_psi`, then release the overlaps. Capture the
   input and full output in both builds. Require unchanged inputs, finite
   active values and exactly one observation of each expected kind. Do not
   expose workspace padding as evidence. The call pattern is illustrated by
   `PP/src/projwfc.f90:895–913`; the probes here are not its atomic orbitals.
5. **Observe the correction only in B.** Inside the reciprocal scalar branch
   (`PW/src/s_psi.f90:239–304`), after the site products fill `ps`, evaluate
   the same final `vkb` product into a separate zeroed buffer with BLAS
   accumulation coefficient zero. Match `ZGEMV` for one column and `ZGEMM`
   otherwise. Preserve the original coefficient-one update into the copy of
   the input. Do not redirect the original output, call `s_psi` with stale
   amplitudes or reconstruct the correction by subtraction. Require A and B
   full outputs to match bitwise, including repeated probes; this does not
   imply identical rounding of the two accumulation modes.
6. **Close and account.** Close every observation stream on its own unit,
   check write status, then finish the QE environment. `PP/src/stop_pp.f90:9–29`
   terminates the process and its MPI branch can delete an open `iunwfc`;
   do not use that unit for evidence or depend on code after `stop_pp`.
   The external supervisor requires normal exit, a complete inventory,
   matching hashes, an allowed file-access log and unchanged staged and
   retained inputs. Quarantine partial attempts and retain their failure
   records. Never splice blocks from a retry.

### Two row checks, not just equal dimensions

For native row $i$ set $h_i=\mathrm{mill}(:,\mathrm{igk\_k}(i,ik))$ and
$g_i=\mathrm{ig\_l2g}(\mathrm{igk\_k}(i,ik))$. For saved triples $m_j$:

- The reference reader finds the unique $j(i)$ with $m_{j(i)}=h_i$ by exact
  integer equality. Require a bijection, not nearest reciprocal vectors.
- Independently require distinct positive $g_i$ and compute
  $r(i)=1+\#\{s:g_s<g_i\}$. QE compacts the occupied global indices in
  increasing order (`PW/src/pw_restart_new.f90:980–991,1053–1134,1531–1559`);
  the non-MPI `splitwf` indexes the packed column with this map
  (`Modules/mp_wave.f90:325–338`). Demand $r(i)=j(i)$ for every row. The
  driver can use $r$ to construct probes without trusting an incoming map.

Thus $(PX)_i=X_{j(i)}$. Require all active loaded coefficients to equal the
saved complex entries under $P$, including signed-zero bytes. Check actual
$k$ and reciprocal columns in inverse bohr separately; do not snap them.
The candidate maps the exported rows by its own label join and the adjudicator
compares raw triples, global indices, probe bytes and responses independently.
Equal coefficients on exchanged rows cannot excuse a failed index check.

### Normalization is a prerequisite

Restrict the first comparison to the unchanged numerical representation.
`upflib/beta_mod.f90:94–116,130–173` includes $4\pi/\sqrt{\Omega}$ in the
radial table; `upflib/init_us_2_acc.f90:92–159` uses the scaled momentum,
real harmonics, site phases and $(-i)^l$. `upflib/qrad_mod.f90:123–140`
uses $4\pi/\Omega$ and `upflib/qvan2.f90:170–210` includes the volume in
zero-transfer `qq_nt`. Do not multiply exported values by these factors again.
Require a reviewed trace from the UPF convention through those routines to
QE's dimensionless coefficient action. Only then encode unchanged numerical
entries in the declared unitless convention, embedding real site blocks with
zero imaginary parts. This is not a unit assignment to radial functions.
Any nontrivial channel rescaling requires a new plan and error analysis.

## Probe and evidence layout

Keep the [preflight schedule](../saved_state/ultrasoft-reference-preflight.md)
in file order: saved bands, $e_1$, the two complex columns, $e_1$ again, then
all coordinate columns in blocks of 16. Append one 20-column gauge control
$(i\psi_2,-i\psi_1,\psi_3,\ldots,\psi_{20})$ using exact component swaps and
sign changes. Compare both outputs against the corresponding transformed
saved-band responses. This phased permutation is not a general mixing test.
Run paired row and channel relabelings and fault injections on detached
copies offline; no extra QE calls. Require each control to exercise the
intended check, not merely to raise an exception:

- Reverse the row order together with all row labels, probes and outputs;
  reverse local channels together with projector columns and both site-block
  axes. Undo the row permutation before comparing. Break one association at
  a time, including point identity and atom offsets. A metadata error stops
  even if equal entries or equivalent atoms conceal it numerically.
- Inject $C(e_1)$ as the stale correction for $e_1+i e_n$ and form the
  corresponding wrong full action. Require a resolved difference from the
  correct observation before claiming sensitivity to stale amplitudes.
- Substitute zero correction and the input for the full response on a
  sensitive probe. The correction check must fail even if the full action
  alone would pass. An insensitive control is unresolved, not a success.

Use separate native-order payloads and a closed manifest keyed by attempt,
build, point, block ordinal and role. Bind request digest, ordered axes,
shape, units, byte count, SHA-256 and parent identities. Proposed payloads:

| Role | Layout, first index varying fastest |
|---|---|
| Miller labels, global indices, channel maps | Signed little-endian int64, explicit axes; triples `(3,n)` and global indices `(n)` |
| Projectors and site blocks | Complex `(n,36)` and two real `(18,18)` arrays per point per build |
| Input, full, correction | Complex `(n,m)` per block; input and full in A and B, correction only in B |

Each real is one little-endian IEEE binary64, each complex a real then
imaginary pair. No record markers, implicit compiler padding or zero-filled
missing data. Reject length overflow, trailing bytes, duplicate keys, missing
or out-of-order blocks, nonfinite components and inconsistent identities.
The planned repeats have distinct ordinals and identical input bytes.
Keep raw arrays external. A compact report must name the worst point, block,
column, error bounds, decision and every unresolved prerequisite.

For the preflight's **illustrative** 1,243 and 1,272 rows the added rotation
brings each build to 168 calls and 2,603 columns. The five block streams and
two factor sets total 264,813,456 bytes. At two points of 2,048 rows the same
subtotal is 690,245,888 bytes. This excludes metadata, mappings, candidate
and adjudication storage, restart copies, QE workspaces and build products.
No measured runtime or peak resource claim follows from these counts.
