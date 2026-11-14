# QE SCF calculator-input preparation

`CalculatorIntegrationEnum.QUANTUM_ESPRESSO` selects this integration.
`QeScfInputPreparer(configuration=...)` translates a calculator-neutral
`PwDftScfRequest` and an exact `StructureResolution` into deterministic `pw.x`
input and exact external pseudopotential requirements.

The preparer performs translation and native input assembly before returning a
`CalculatorInputRecord`. It does not stage files, execute `pw.x`, normalize
outputs, or authorize scientific acceptance.

The neutral specification stores its electronic convergence threshold in eV.
QE configuration stores the native `electronic_tolerance_ry` and a separate
`electronic_atol_ry`. The latter is only the absolute tolerance used to qualify
the eV-to-Ry mapping. It is not rendered as `conv_thr` and is not a scientific
convergence threshold.

## Documents

- [Implementation](implementation.md)
- [Schematics](schematics.md)
- [Numeric contract](numeric.md)
- [Scientific semantics](scientific.md)
- [`QeScfInputPreparer`](QeScfInputPreparer/)

## Defect extension status

The translator maps integral `delta_n_electrons` to QE `tot_charge`, derives
collinear `nspin`, emits a constrained `tot_magnetization`, maps a common
per-species scalar initial moment to `starting_magnetization(i)`, and checks
bound pseudopotential filenames. Different site moments for one QE species are
rejected because the native species-level field cannot represent them.

Complete defect evidence additionally requires normalization that preserves the
implemented QE positive-charge convention, exact spin intent, exact
pseudopotential identities, and unsupported-intent rejection. Neutral Si:P
requires collinear spin polarization and doublet intent while
`delta_n_electrons == 0`.

The resulting input does not authorize `pw.x` execution.
