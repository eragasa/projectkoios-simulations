# `PwDftSimulation`

Immutable calculator-neutral plane-wave DFT scientific intent. It retains exact structure dependency identity, exchange-correlation intent, charge state, spin treatment, and explicitly bound pseudopotential records. Decoded geometry belongs to `ResolvedPwDftSimulation` so canonical structure bytes are not duplicated.

The simulation does not carry a provider calculation string. SCF and relaxation identity belongs to their corresponding neutral specifications; provider integrations translate those specifications into their own native calculation enums during input assembly.
