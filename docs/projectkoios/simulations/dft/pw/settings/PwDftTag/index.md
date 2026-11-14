# `PwDftTag`

String enumeration of calculator-neutral plane-wave DFT setting identities covered by `PW_DFT_TAG_ALIGNMENT_REGISTRY`: `wavefunction_cutoff`, `scf_tolerance`, `occupation_method`, `smearing_width`, `spin_treatment`, `exchange_correlation`, `unit_cell`, and `k_points`.

Provider calculation modes are intentionally excluded. Workflow specifications carry neutral SCF or relaxation identity, while each calculator integration owns its native calculation vocabulary.
