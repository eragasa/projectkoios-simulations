# QE PW-to-Wannier90 input preparation

This module prepares the native `pw2wannier90.x` input file and binds it to the
exact `.nnkp` and parent NSCF saved-state dependencies required for a run.
Preparation has no filesystem or calculator effects.

The public action boundary is:

```python
QePwToWannier90Inputs(configuration=configuration).prepare()
```

`QePwToWannier90Inputs` owns the reviewed configuration and encapsulates the
private preparation implementation. Its argument-free `prepare()` method returns
`QePwToWannier90PreparedInputs`.

## Documents

- [`QePwToWannier90Inputs`](QePwToWannier90Inputs/)
- [`QePwToWannier90PreparedInputs`](QePwToWannier90PreparedInputs/)
- [`QePwToWannier90InputFile`](QePwToWannier90InputFile/)
