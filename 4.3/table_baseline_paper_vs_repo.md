| System | Task | Metric | Dataset | Reported numbers |
|--------|------|--------|---------|------------------|
| **Original literature** | | | | |
| SIEM (SOC paradigm) | Signature match + alert/time-window correlation | Vendor-specific (TPR/FPR, MTTR) | Production SOC logs | No canonical open benchmark |
| WATSON (NDSS'21) | Session-level **behavior abstraction** | Behavior-cluster F1 ≈92.8% (benign); malicious P ≈98% | Linux audit logs (paper deployment) | Not edge-set PRF |
| Captain (NDSS'25) | **Real-time** intrusion detection (gradient rules + tag propagation) | All attacks detected; FPR ≈0.021% | DARPA TC / TRACE | Not post-hoc edge reconstruction |
| **This repo** (`results_431.csv`, ρ=3000) | | | | |
| SIEM | Attack-edge reconstruction | P/R/F1 on `attack_edge_set` | Synthetic 20 campaigns / 100 GT edges | P=0, R=0, F1=0 |
| WATSON | Attack-edge reconstruction | P/R/F1 on `attack_edge_set` | Synthetic 20 campaigns / 100 GT edges | P=0.0020, R=1.0, F1=0.0040 (FP≤50000) |
| Captain | Attack-edge reconstruction | P/R/F1 on `attack_edge_set` | Synthetic 20 campaigns / 100 GT edges | P=0.0306, R=1.0, F1=0.0594 |
| LLM-Trace | Attack-edge reconstruction | P/R/F1 on `attack_edge_set` | Synthetic 20 campaigns / 100 GT edges | P=0.96, R=0.96, F1=0.96 |

**Why mismatch is expected (not reproduction failure)**

- **Different tasks**: papers optimize behavior abstraction (WATSON) or inline detection (Captain/SIEM); this repo scores predicted vs GT **attack-edge sets** after graph construction.
- **Different implementations & data**: in-repo SIEM/WATSON/Captain are paradigm stubs (`engine_siem/watson/captain`); omit clustering, tag propagation, and full rule learning; benchmark is synthetic ZTA (20 campaigns, LotL, ρ=3000), not DARPA TC or paper audit logs.
- **Different success criteria**: high paper scores (WATSON F1≈93%, Captain 100% detection / 0.021% FPR) do not measure precision under hub **dependency explosion**; repo Captain R=1.0 with FP=3168 is the intended choke-point failure mode, not a failed re-run of NDSS numbers.

**Misleading claims to fix**

| Location | Issue |
|----------|-------|
| `rewrite_eval_setup.md` L6 | “正交对比…断层式优势” reads as beating original paper metrics; should state simplified reimplementations + non-comparable tasks. |
| `rewrite_eval_setup.md` L4 | “真实复现” refers to ZTA scenario synthesis, not reproducing WATSON/Captain evaluations. |
| `rewrite_abstract_intro.md`, `rewrite_conclusion.md` | MTTR “hours→minutes” conflates 4.5.2 single-campaign cold start (~15–18 s), batch `Time_ms`≈928 s (`results_431.csv`), and illustrative human 2700 s. |
| `build_separate_experiment_reports.py` `build_43()` L218 | Describes SIEM/WATSON/Captain without “simplified in-repo reimplementation, not official code” disclaimer (numbers themselves are accurate). |
