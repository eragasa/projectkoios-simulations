# Quantum ESPRESSO calculation control

`QePwCalculationCard` renders one typed `QePwCalculationEnum` value as the exact Quantum ESPRESSO `calculation` assignment in `&CONTROL`. The provider-owned enum is defined in `projectkoios.integrations.quantumespresso.pw.calculation`; raw QE strings appear only when `to_wire()` is called for lexical rendering.
