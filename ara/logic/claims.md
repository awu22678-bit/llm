# Claims

## C01: C027 bibliography reconciliation preserves scientific scope
- **Statement**: C027 corrects seven residual bibliography metadata errors while leaving experiments, figures, tables, scientific conclusions, and reviewer-closure status unchanged.
- **Status**: supported
- **Provenance**: ai-executed
- **Falsification criteria**: A non-bibliography scientific change is present in C027, or R1.3/R1.4/R2 status differs from C026.
- **Proof**: [`codex修改和思考/06_完整修订账本/REVISION_LEDGER.md`, `llncs_submit/main.tex`]
- **Dependencies**: []
- **Tags**: bibliography, scope-control, camera-ready

## C02: C027 delivery package passes reproducibility gates
- **Statement**: The C027 manuscript has 33 matched citations, passes 55 tests plus 16 subtests, builds to an 18-page PDF with zero `Overfull` boxes, and its minimal ZIP independently compiles to 18 pages.
- **Status**: supported
- **Provenance**: ai-executed
- **Falsification criteria**: Any recorded hash mismatches, a test fails, citation coverage differs from 1--33, or isolated ZIP compilation fails.
- **Proof**: [`evidence/README.md`, `camera_ready/HANDOFF_CAMERA_READY.md`]
- **Dependencies**: [C01]
- **Tags**: delivery, reproducibility, validation
