# `projectkoios.integrations.quantumespresso.pw.execution`

`QePwSimulationExecutor` consumes an exact `CalculatorInputRecord` and deployed `QePwPseudopotential` values. Construction verifies that prepared external requirements exactly match the bound artifact identities and that every pseudopotential has a local path. Execution re-verifies each source path and the bytes copied into its temporary staging file before atomic replacement, then delegates only an explicitly authorized `pw.x` process launch to `CalculatorExecutor`.

Missing or changed deployment files, staged-byte mismatches, and other staging failures produce failed-preflight execution evidence before `pw.x` starts. Prepared input, a local path, or test selection never grants execution authority.
