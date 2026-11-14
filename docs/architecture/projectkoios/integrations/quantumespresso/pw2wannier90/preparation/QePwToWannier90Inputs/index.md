# `QePwToWannier90Inputs`

`QePwToWannier90Inputs(configuration=...)` owns one
`QePw2Wannier90InputConfiguration`. Its argument-free `prepare()` method renders
the deterministic native `&INPUTPP` file and returns the exact dependency-bound
input bundle.

The action does not stage files or execute `pw2wannier90.x`.
