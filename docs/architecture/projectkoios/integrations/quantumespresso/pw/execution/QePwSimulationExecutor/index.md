# `QePwSimulationExecutor`

The initialized executor owns a QE `CalculatorInputRecord`, a nonempty tuple of deployed `QePwPseudopotential` values, the `pw.x` executable, working directory, output filename, optional timeout, and `execution_authorized` flag. Its argument-free `execute()` action rejects an unauthorized request before staging. Construction also rejects execution-output names that would overwrite a prepared artifact or pseudopotential staged in the working directory.

Construction requires exact correspondence between prepared external requirements and the bound pseudopotentials. For an authorized request, the executor re-verifies each source path, computes the byte size and SHA-256 of the copied temporary file, atomically installs only an exact match, and then invokes `CalculatorExecutor`. Missing, changed, or mismatched deployment bytes are recorded as failed preflight before an exception is raised.
