# `QeScfInputPreparer`

`configuration` holds explicit QE-native policy. `prepare(request, structure)`
validates the exact calculator-neutral request and `StructureResolution`, then
assembles deterministic `pw.in` bytes and pseudopotential requirements in a
`CalculatorInputRecord`.

The converted neutral electronic threshold must agree with
`configuration.electronic_tolerance_ry` within the absolute Ry-valued
`configuration.electronic_atol_ry`. Only `electronic_tolerance_ry` is rendered
as `conv_thr`; the comparison tolerance is not calculator input.
