# C031 camera-ready keyword capitalization revision

Date: 2026-09-16 (Asia/Shanghai)

## Requested change

Capitalize the initial letters of all first-page keywords, following the publication-chair request.

## Source change

Old:

```latex
\keywords{Zero Trust \and compliance auditing \and provenance graph \and single-path evaluation protocol \and large language model}
```

New:

```latex
\keywords{Zero Trust \and Compliance Auditing \and Provenance Graph \and Single-Path Evaluation Protocol \and Large Language Model}
```

No other manuscript text, result, figure, author metadata, or formatting instruction was changed.

## Archived C030 inputs

- `ISPEC2026_LLM_Trace_Camera_Ready_C030.pdf`
- `ISPEC2026_LLM_Trace_LaTeX_Submission_C030.zip`
- `main_C030.tex`

## C031 deliverables

- `F:\llm_trace_exp\ISPEC2026_LLM_Trace_Camera_Ready.pdf`
- `F:\llm_trace_exp\ISPEC2026_LLM_Trace_LaTeX_Submission.zip`

SHA-256:

- PDF: `E8CDB8091AF65906DB43289B1E1D81556D52FC4C656F67D897E5E3063C2D5497`
- ZIP: `BAD29DB536E8B4DFFDF6C92852A7AFE2F5FA469C33793457E68979D21C81B944`

## Verification

- ZIP contents: `main.tex`, `llncs.cls`, `figures/image1.pdf`.
- The ZIP was extracted into a clean directory and compiled independently with Tectonic 0.17.0 using cached resources and two reruns.
- Compilation produced no LaTeX errors, undefined-control-sequence errors, emergency stops, or fatal errors.
- Output remains 18 pages on 612 x 792 pt pages.
- All 18 rendered pages from the package build and clean ZIP build were pixel-identical.
- A case-sensitive text comparison against C030 showed only the requested capitalization changes in the keyword line.

The project `acceptance-loop` Pilot gate is not applicable because this revision does not modify or advance any Pilot experiment step; the camera-ready-specific checks above serve as the delivery gate.
