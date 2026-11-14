# QE relaxation input assembly schematics

## Native assembly and preparation

```mermaid
flowchart LR
    specification[PwDftRelaxationSpecification]
    structure[StructureResolution]
    config[QE mode configuration]
    assembler{Initialized assembler}
    native[QePwInputFile]
    preparer[QePwRelaxationInputPreparer]
    prepared[CalculatorInputRecord]

    specification --> assembler
    structure --> assembler
    config --> assembler
    assembler -->|QePwRelaxInputAssembler| native
    assembler -->|QePwVcRelaxInputAssembler| native
    specification --> preparer
    config --> preparer
    native --> preparer --> prepared
```

## Electronic-threshold qualification

```mermaid
flowchart LR
    neutral[Neutral energy_tolerance_ev]
    conversion[eV-to-Ry conversion]
    converted[Converted threshold in Ry]
    native[electronic_tolerance_ry]
    atol[electronic_atol_ry]
    compare{Absolute difference within atol?}
    input[QePwInputFile with conv_thr]
    reject[Reject assembly]

    neutral --> conversion --> converted --> compare
    native --> compare
    atol -. comparison policy only .-> compare
    compare -->|yes| input
    compare -->|no| reject
```

## Authority boundary

```mermaid
flowchart LR
    native[QePwInputFile]
    prepared[CalculatorInputRecord]
    authority[Separate execution authority]
    execution[pw.x execution]
    evidence[Normalized evidence]
    acceptance[Scientific acceptance]

    native --> prepared --> authority --> execution --> evidence --> acceptance
    native --x execution
    prepared --x acceptance
```
