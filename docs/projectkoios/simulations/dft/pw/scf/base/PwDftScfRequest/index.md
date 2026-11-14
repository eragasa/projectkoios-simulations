# `PwDftScfRequest`

Occurrence envelope containing `evaluation_id` and one exact `PwDftScfSpecification`. The specification carries calculator-neutral SCF scientific intent; `evaluation_id` identifies a particular requested occurrence and is excluded from canonical specification identity.

Provider integrations select their own native calculation vocabulary when assembling input. The request does not contain a Quantum ESPRESSO or VASP calculation string.
