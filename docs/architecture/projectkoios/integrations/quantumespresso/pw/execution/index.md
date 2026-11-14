# `projectkoios.integrations.quantumespresso.pw.execution`

`QePwSimulationExecutor` consumes an exact `CalculatorInputRecord` and deployed `QePwPseudopotential` values. Construction verifies that prepared external requirements exactly match the bound artifact identities and that every pseudopotential has a local path. Execution re-verifies each source path and the bytes copied into its temporary staging file before atomic replacement, then delegates only an explicitly authorized `pw.x` process launch to `CalculatorExecutor`.

The executable is an exact `CalculatorExecutableBinding`, not a bare path. An authorized attempt verifies its declared bytes, publishes a private `.projectkoios-pw.x` copy without replacement, and re-verifies that copy before process entry. Existing private copies are never overwritten. The mutable working directory still does not provide descriptor-bound process entry.

Missing or changed deployment files, staged-byte mismatches, and other staging failures produce failed-preflight execution evidence before `pw.x` starts. Prepared input, a local path, or test selection never grants execution authority.
