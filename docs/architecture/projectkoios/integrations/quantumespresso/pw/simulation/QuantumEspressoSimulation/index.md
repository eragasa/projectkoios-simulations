# `QuantumEspressoSimulation`

Immutable operational bundle with public `input_file`, `pseudopotentials`, `input_filename`, and `output_filename` fields. `input_file` is an exact `QePwInputFile`. Every pseudopotential must be an exact `QePwPseudopotential` with a verified non-null `path`; symbols and filenames must be unique, and calculator-local input and output basenames must differ.
