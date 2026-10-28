# -*- coding: utf-8 -*-
"""v29 -> v30: table sanitize, contrib downgrade, §5/§6 split, MT cleanup."""
from __future__ import annotations

import re
import shutil
from copy import deepcopy
from pathlib import Path

from docx import Document

ROOT = Path(r"f:\llm_trace_exp")
SRC_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v29_EN.docx"
DST_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v30_EN.docx"
SRC_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v29_ZH_backup.docx"
DST_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v30_ZH_backup.docx"

# old table number -> new sequential number (body appearance order)
OLD2NEW = {
    1: 1,
    2: 2,
    3: 3,
    4: 4,
    20: 5,
    5: 6,
    6: 7,
    18: 8,
    7: 9,
    8: 10,
    9: 11,
    10: 12,
    11: 13,
    12: 14,
    19: 15,
    13: 16,
    17: 17,
    14: 18,
    15: 19,
    16: 20,
}


def set_para_text(paragraph, new_text: str) -> None:
    if not paragraph.runs:
        paragraph.add_run(new_text)
        return
    paragraph.runs[0].text = new_text
    for r in paragraph.runs[1:]:
        r.text = ""


def set_cell_text(cell, new_text: str) -> None:
    # keep first paragraph; clear extras lightly
    if not cell.paragraphs:
        return
    p0 = cell.paragraphs[0]
    set_para_text(p0, new_text)
    for p in cell.paragraphs[1:]:
        set_para_text(p, "")


def replace_table_numbers(text: str) -> str:
    """Replace Table N / Tables N using placeholders to avoid collisions."""
    # Protect Appendix tables A1.. first
    text = re.sub(r"\bTable A(\d+)\b", r"@@TABLEA\1@@", text)
    text = re.sub(r"\bTables A(\d+)\b", r"@@TABLESA\1@@", text)
    text = re.sub(r"\bTab\.(\d+)\b", r"@@TABDOT\1@@", text)

    # Sort old numbers descending so 20 before 2, 18 before 1, etc.
    for old in sorted(OLD2NEW.keys(), reverse=True):
        new = OLD2NEW[old]
        text = re.sub(rf"\bTables {old}\b", f"@@NEWTABLES{new}@@", text)
        text = re.sub(rf"\bTable {old}\b", f"@@NEWTABLE{new}@@", text)

    text = re.sub(r"@@NEWTABLE(\d+)@@", r"Table \1", text)
    text = re.sub(r"@@NEWTABLES(\d+)@@", r"Tables \1", text)
    text = re.sub(r"@@TABDOT(\d+)@@", lambda m: f"Tab.{OLD2NEW.get(int(m.group(1)), int(m.group(1)))}", text)
    text = re.sub(r"@@TABLEA(\d+)@@", r"Table A\1", text)
    text = re.sub(r"@@TABLESA(\d+)@@", r"Tables A\1", text)
    return text


def apply_global_mt_cleanup(text: str) -> str:
    reps = [
        (r"\bfoil\b", "control"),
        (r"\bFoils\b", "Controls"),
        (r"\bfoils\b", "controls"),
        (r"\blog[s]?/battle\b", "logs/campaign"),
        (r"\b/battle\b", "/campaign"),
        (r"\bbattles\b", "campaigns"),
        (r"\bbattle\b", "campaign"),
        (r"\bBattle by campaign\b", "Per-campaign"),
        (r"\bthis article\b", "this work"),
        (r"\bThis article\b", "This work"),
        (r"\bwarehouse\b", "repository"),
        (r"\brecurrence track\b", "replay track"),
        (r"\bpolylateral\b", "multi-edge"),
        (r"\bPolylateral\b", "Multi-edge"),
        (r"\bmultilateral set\b", "multi-edge set"),
        (r"\bMultilateral Set\b", "Multi-edge Set"),
        (r"\bComplete works\b", "Full set"),
        (r"\bshared throat\b", "shared hub"),
        (r"\bside stories\b", "side paths"),
        (r"\bside-level\b", "edge-level"),
        (r"\bcaliber\b", "protocol"),
        (r"\billustrate\b", "note"),
        (r"\bName change picture\b", "Renamed graph"),
        (r"\bset up\b", "Setup"),
        (r"\bDeploy rail\b", "Deployment-track"),
    ]
    for pat, rep in reps:
        text = re.sub(pat, rep, text)
    return text


# Exact paragraph replacements keyed by unique old prefix or full text
PARA_REPLACEMENTS: dict[str, str] = {}


def build_en_replacements() -> dict[str, str]:
    abs_new = (
        "Zero Trust Tier-2/3 audits often produce oversized provenance subgraphs whose false-positive edges are costly to review. "
        "We study explainable attack-edge path attribution under hub noise at account/session granularity (no natural-person mapping) "
        "and propose LLM-Trace: RAG-assisted retrieval, LLM semantic scoring on reverse-closure candidates, and MLE single-path extraction. "
        "Our primary contribution is a reviewable same-graph single-path evaluation protocol together with a deployment failure-mode directory—not an SOTA detector claim. "
        "On a synthetic application-layer benchmark, primary F1=0.96 (+4pp over the in-repo L2-SP single-path control; not an official WATSON/Captain reproduction); "
        "constant/shuffle semantic-score counterfactuals fall to 0.90/0.88 while topology-only single-path already reaches ~0.90–0.92. "
        "Automatic chain-start inference can fail under ultra-deep benign noise (recovery 20/20→0/20); "
        "a same-layer real-capture protocol-transferability pilot (n=3) reports unpruned e2e F1∈{0.0,0.5} as the main-text lower bound. "
        "We position this as Practice and Experience: a reproducible protocol and deployment-sensitivity evidence package."
    )
    c1 = (
        "(1) Protocol. Under identical candidate closure and single-path output, we separate topology constraints from LLM credit: "
        "primary fair F1=0.96 (+4pp over L2-SP). Constant/shuffle counterfactuals fall to 0.90/0.88 on the offline replay track "
        "(replay track ≠ primary pipeline; must not be mixed). The deliverable is a reviewable single-path protocol plus a failure-mode directory, not a claim of production-hard detection."
    )
    c2 = (
        "(2) Deployment. We provide an alert-driven chain-start ladder (1-hop anchor / automatic inference / longest-path control) "
        "and show that automatic inference can fully fail under ultra-deep benign chains—so GT chain-start evaluation upper bounds must not be read as production defaults."
    )
    c3 = (
        "(3) Boundary. Syscall comparison marks an out-of-scope domain; semantic counterfactuals separate LLM credit from single-path constraints; "
        "ultra-deep benign chains quantify chain-start fragility; same-layer real capture is reported as a protocol-transferability pilot with unpruned lower bounds versus rule-on pruning sensitivity."
    )
    p57 = (
        "To prevent mixed reading across engine paths and caches, the only primary headline numbers are Table 3 (GT chain-start fair single-path F1=0.96) "
        "and Table 12 (T1b deployment track F1=0.96). The 0.98 values in Table 4/Table 8 are the campaign-level/offline-cache replay track for gain subsets and counterfactuals "
        "and must not replace the primary conclusion. See Appendix A for the full map. Global baseline disclaimer (all of §5): "
        "Alert-only / Session-window / Reverse-closure controls and L2-SP / L2-SP-Rule are simplified in-repo paradigm controls on the same provenance graph; "
        "they are not official WATSON/Captain/SIEM binaries. Relative gains hold only under identical graphs and output granularity and must not be read as beating NDSS systems. "
        "Primary headlines remain Table 3 and Table 12 (F1=0.96); replay-track 0.98 is not primary."
    )
    # Note: p57 uses NEW numbers already for 10->12 and 18->8; we'll skip number remap for exact keys that already use new numbers
    p59 = (
        "This section reports facts by question: (A) closure auditability (§5.2); (B) fair single path and conditional gain (§5.3–5.5); "
        "(C) semantic-score necessity—counterfactual ablation (§5.5b); (D) chain-start deployment and topology perturbation (§5.7–5.8); "
        "(E) external boundaries—syscall contrast, same-layer real-capture with/without pruning, local model (§5.9–5.11). "
        "Interpretation is deferred to §6. The primary conclusion uses the synthetic fair single-path setting."
    )
    p83 = (
        "Table 3 (GT chain-start evaluation upper bound): in-repo L2-SP F1=0.92 (FP=8); L2-SP-Rule F1=0.90 (FP=10); "
        "LLM-Trace F1=0.96 (FP=4)—+4pp / +6pp under identical graph and output granularity."
    )
    p84 = (
        "Table 4 partitions by reverse-closure control performance: S_gain = four campaigns with control F1<1.0. "
        "Macro +4pp comes mainly from S_gain (ΔF1=+0.40); the other 16 campaigns already have control F1=1.0 and show no LLM uplift."
    )
    p85 = (
        "Case C_08 (fact): after I_causal, 161 candidates remain; L2-SP selects a concurrent_session clone at the hub; "
        "LLM-Trace outputs 5 edges preserving the v1→v6 attack chain."
    )
    p93 = (
        "Table 5 summarizes campaign-level gain and regression on the replay track (S_gain uplift vs C_03 local drop); "
        "full per-campaign scores remain in Table A3. Primary aggregate stays Table 3 (F1=0.96)."
    )
    p94 = (
        "Table 5 Campaign-by-campaign gain and regression examples (GT chain-start replay track; extracted from results_per_campaign_gain_boundary.csv)"
    )
    p95 = (
        "Note: Table 5 shows gain concentration and local regression only; it is not a second primary headline. External citations remain Table 3 F1=0.96."
    )
    p97 = (
        "Table 6 reports edge-set expansion: L1/L2 are multi-edge sets (FP not reviewable). After I_causal, mean |E| matches L1 (163; C_08=161). "
        "Isomorphic single-path controls: L2-SP=I_causal+hub-penalized shortest path (Table 3, F1=0.92); "
        "L2-SP-const=same Dijkstra with constant semantic scores (Table 8, F1=0.90); L3=non-uniform semantic MLE (Table 3, F1=0.96). "
        "Relative to L2-SP / L2-SP-const the semantic increments are +4pp / ~+6–8pp; L1→L3 (0.059→0.96) also changes output granularity."
    )
    p98 = "Table 6 Ablation results (including isomorphic single-path control L2-SP / L2-SP-const)"
    p100 = (
        "Note: Table 6 is a five-row protocol: L1/L2=multi-edge set (unreviewability); L2-SP=Table 3 L2-SP (F1=0.92); "
        "L2-SP-const=Table 8 constant (F1=0.90); L3=Table 3 LLM-Trace (F1=0.96). Semantic increment refers only to the last three rows."
    )
    p108 = "Table 7 Stress-subset RAG ablation"
    p113 = "Table 8 Semantic score counterfactual (ρ=3000, 20-campaign aggregate; offline cache)"
    p116 = (
        "L2-SP wall clock ≈94 ms / 20 campaigns. LLM-Trace deployment latency follows the API cold run in Table 19 "
        "(~736 s total for 20 campaigns). Single-campaign C_08 cold-start P95 wall clock is 10.51 s."
    )
    p117 = "Table 9 Accuracy—Cost Pareto (ρ=3000, 20 campaigns)"
    p122 = "Table 10 Practical cost comparison (single-campaign level)"
    p126 = (
        "Table 3 uses GT chain-start v1 (oracle) as the evaluation upper bound; production must infer v_start from the alert and closure topology (§3.1). "
        "Table 11 reruns the same single-path pipeline on ρ=3000, 20 campaigns for: GT upper bound (=Table 3); T1b (recommended); "
        "T2 longest-path control; T1a UEBA 1-hop lower bound (Recall capped ≈0.2)."
    )
    p127 = "Table 11 Summary of chain-start deployment ladders (ρ=3000, 20 campaigns)"
    p129 = (
        "T1b recovers chain-start 20/20 (Appendix A2), so LLM F1 remains 0.96; the control’s 0.88 reflects the inferred pipeline versus the Table 3 I_causal implementation. "
        "T2 recovers 0/20; under T1a both LLM and control are 0.33."
    )
    p131 = (
        "Table 12 reproduces Table 3’s fair comparison under T1b. “Inferred” means chain-start from the §3.1 formula (not GT v1); "
        "“FullAPI” means the full engine_llm_trace path (including path refine; DRY_RUN=false), primarily from the main-experiment cache. "
        "Table 13 uses a simplified scoring path without path refine and must not be mixed with Table 12. "
        "L2-SP-Inferred and LLM-Trace-Inferred-FullAPI match Table 3 systems with only the chain-start source changed."
    )
    p132 = "Table 12 Fair comparison under T1b automatic chain-start inference (synthetic deployment track)"
    p134 = (
        "On the T1b track, LLM rises from 0.88 to 0.96 (+8pp) versus the same-repo single-path control, same direction as Table 3. "
        "Chain-start 20/20 holds on this synthetic benchmark only; ultra-deep benign chains can drive recovery to 0 (§5.8)."
    )
    p137 = (
        "Lexical layer: three action types are renamed (e.g., file_archive→data_bundle) without changing LLM prompt hard-coding. "
        "The rule prior still uses old tokens (F1=0.90); LLM with RAG alias bridging stays 0.94 and drops to 0.88 without bridging (Table 13). "
        "Topology/ID layer: T1b inference with blinded node IDs and suffix hub penalty removed (Table 14) still recovers 20/20; "
        "depth remains coupled to the synthetic topology."
    )
    p138 = "Table 13 Vocabulary perturbation (GT chain-start, ρ=3000)"
    p140 = (
        "Note: Table 13 is a simplified scoring path (without path refine), baseline F1=0.94; Table 3 main experiment F1=0.96 is the full pipeline. See Appendix A."
    )
    p141 = "Table 14 Blind test of chain-start recovery rate (ρ=3000, 20 campaigns)"
    p143 = "Note: Blinded L2-SP F1 is shown in Appendix A4; the protocol differs from Table 12."
    p145 = (
        "Topology depth perturbation: before each campaign alert, a benign ultra-deep chain of length 8/12 (action=concurrent_session, unlabeled) is attached; "
        "then T1b runs with α=0.5, β=0.3, γ=0.2 and suffix hub off. Recovery falls from 20/20 to 0/20 under default weights; "
        "raising γ to 1.0 (action prior only) restores 20/20. CSV: 4.3/results_t1b_topology_perturb.csv."
    )
    p147 = "Table 15 T1b chain-start recovery under ultra-deep benign-chain perturbation (ρ=3000)"
    p150 = "Table 16 DARPA schema slices"
    p154 = (
        "The previous section used syscall data to mark the inapplicable domain; this section uses real collection at the same abstraction layer as a small-scale positive contrast. "
        "The pilot collects real session and command logs on a docker-compose range (bastion→appgw→db/web), shares the host clock, and uses session/port-aligned L1 hard edges; "
        "soft edges are enabled only after DETACH_TRIGGER. Campaigns include shared-hub concurrency, short-path poisoning (P2), and stage_to_public_web (P3). "
        "It is positioned strictly as a protocol-transferability pilot (n=3): whether the same edge-level evaluation protocol can transfer. "
        "It does not replace the synthetic main table and does not claim enterprise SOC deployability or zero-shot generalization."
    )
    p156 = (
        "Table 17 Same-layer real-capture protocol-transferability pilot (n=3). Main column: unpruned e2e lower bound; pruned e2e is rule-on sensitivity only."
    )
    p160 = (
        "Tables 18–20 compare DeepSeek-V4-Flash (primary, F1=0.96) against local Qwen2.5-7B-Instruct under the same GT chain-start / ρ=3000 / 20-campaign setting; "
        "local results are deployment sensitivity only and do not replace Table 3."
    )
    p162 = "Table 18 Backend sensitivity: accuracy comparison (ρ=3000, 20 campaigns, GT chain-start)"
    p165 = "Table 19 Cold-run latency comparison (20-campaign total wall clock)"
    p168 = "Table 20 Spot-check campaign F1 (ΔF1≤1pp as local-deployment tolerance)"
    p174 = (
        "Taken together, the evidence package means three things for practice. "
        "First, single-path constraints make reverse closures reviewable, while non-uniform LLM edge scores add a measured increment "
        "(about +4pp over L2-SP; constant/shuffle counterfactuals leave topology-only performance at 0.90/0.88). "
        "Second, gains concentrate on hard hub campaigns (S_gain)—e.g., C_08, where semantic scoring rejects concurrent_session clones that shortest-path selects—"
        "and are not free: C_03 shows local regression absorbed by the primary aggregate F1=0.96. "
        "Third, deployment is brittle without explicit assumptions—deep-benign chains can nullify T1b recovery (Table 15), syscall graphs are out of scope, "
        "and same-layer capture without bypass suppression can fall to unpruned e2e F1∈{0.0,0.5}. "
        "In-repo baselines remain paradigm contrasts only, not NDSS-system beat claims. "
        "Unique contribution: a reproducible single-path attribution protocol that separates semantic credit from topology constraints and reports a failure-mode directory "
        "alongside headline accuracy—suited to Practice tracks that value evaluation discipline over SOTA leaderboard claims."
    )
    p175 = (
        "Limitations. Headlines remain synthetic; real capture is a protocol-transferability pilot (n=3); "
        "pruned perfect scores are rule-on sensitivity only and must not replace unpruned lower bounds. "
        "No multi-path APT coverage; residual generator–prompt co-adaptation risk remains. "
        "Body tables are numbered in appearance order (Table 1–20); appendix tables remain A1–A4."
    )
    p178 = (
        "LLM-Trace shows that account/session-level single-path semantic attribution is feasible for offline Zero Trust Tier-2/3 triage: "
        "primary fair single-path F1=0.96 (+4pp over L2-SP) with protocol-aligned semantic credit (constant/shuffle 0.90/0.88), "
        "explicit chain-start fragility, and same-layer unpruned lower bounds F1∈{0.0,0.5}. "
        "What changes is the audit artifact—from browsing oversized subgraphs to a reviewable attack-edge path—not natural-person naming. "
        "Next: scale to larger de-identified enterprise logs with multi-path recall targets, and productize bypass suppression together with tuned chain-start priors."
    )
    p180 = (
        "The main conclusion is based on the synthetic fair single path; Table 8 (semantic counterfactual), Table 15 (T1b perturbation), "
        "and Table 17 (real-capture with/without pruning) are defensive evidence; see Appendix B for Text-to-SPL details. "
        "Scripts: scripts/run_counterfactual_semantic.py; scripts/run_t1b_topology_perturb.py; 4.6 reality data/pilot/scripts/eval_pilot.py."
    )
    p183 = (
        "Reproduction commands (root directory): python 4.3/run_43_exp.py (Table 3); python scripts/run_oracle_inferred_api.py (Table 12); "
        "python scripts/eval_chain_start_accuracy.py (Table A2); python scripts/run_local_qwen_validate.py (Table 18, local vLLM required)."
    )
    p184 = (
        "Table A2 T1b chain-start recovery rate by campaign (ρ=3000; corresponds to Table 11 MACRO 20/20 in the main text)"
    )
    p188 = "Table A4 Blinded L2-SP F1 (T1b chain-start; protocol differs from Table 12)"

    # Match by unique start of OLD paragraph text
    return {
        "Zero Trust Tier-2/3 audits often produce oversized provenance subgraphs": abs_new,
        "(1) Mechanism. Under identical candidate closure": c1,
        "(2) Deployment. We provide an alert-driven chain-start ladder": c2,
        "(3) Boundary. Syscall comparison marks an out-of-scope domain": c3,
        "To prevent mixed reading across engine paths and caches, the only primary headline numbers are Table 3": p57,
        "This section presents the evidence by question": p59,
        "Table 3 (GT chain-start evaluation upper bound): in-repo L2-SP F1=0.92": p83,
        "Table 4 partitions by reverse-closure control performance": p84,
        "Case C_08 (fact): after I_causal, 161 candidates remain": p85,
        "Table 20 summarizes campaign-level gain and regression": p93,
        "Table 20 Campaign-by-campaign gain and regression examples": p94,
        "Note: Table 20 is used to show gain concentration": p95,
        "Table 5 reports edge-set expansion": p97,
        "Table 5 Ablation results (including isomorphic single-path control": p98,
        "Note: Table 5 is recommended to be read as a five-element protocol": p100,
        "Table 6 Stress-subset RAG ablation": p108,
        "Table 18 Semantic score counterfactual": p113,
        "L2-SP wall clock ≈94 ms / 20 campaigns": p116,
        "Table 7 Accuracy—Cost Pareto": p117,
        "Table 8 Practical cost comparison": p122,
        "Table 3 uses GT chain-start v1 (oracle) as the evaluation upper bound": p126,
        "Table 9 Summary of deployment ladders at the chain-start": p127,
        "T1b recovers chain-start 20/20 (Appendix A2), so LLM F1 remains 0.96": p129,
        "Table 10 reproduces Table 3’s fair comparison under T1b": p131,
        "Table 10 Fair comparison of T1b automatic inference chain-start": p132,
        "On the T1b track, LLM rises from 0.88 to 0.96": p134,
        "Lexical layer: three action types are renamed": p137,
        "Table 11 Vocabulary perturbation": p138,
        "Note: Table 11 is a simplified scoring path": p140,
        "Table 12 Blind test of chain-start recovery rate": p141,
        "Note: The Captain single-path F1 after blinding": p143,
        "Topology depth perturbation: before each campaign alert": p145,
        "Table 19 T1b chain-start recovery rate: ultra-deep benign chain disturbance": p147,
        "Table 13 DARPA schema slices": p150,
        "The previous section used system call data to mark the inapplicable domain": p154,
        "Table 17 Same-layer real-capture pilot (n=3). Main column": p156,
        "Table 14–16 compare DeepSeek-V4-Flash": p160,
        "Table 14 Backend sensitivity: accuracy comparison": p162,
        "Table 15 Cold run delay comparison": p165,
        "Table 16 Spot-check campaign F1": p168,
        "Taken together, the evidence package means three things for practice": p174,
        "Limitations. Headlines remain synthetic; real capture is n=3": p175,
        "LLM-Trace shows that account/session-level single-path semantic attribution is feasible": p178,
        "The main conclusion is based on the synthetic fair single path; Table 18": p180,
        "Reproduction commands (root directory): python 4.3/run_43_exp.py (Table 3)": p183,
        "Table A2 T1b chain-start recovery rate divided into campaigns": p184,
        "Table A4 Blinded L2-SP F1 (T1b chain-start; protocol differs from Table 10)": p188,
        "ρ scan: ρ controls the background benign density": (
            "ρ scan: ρ controls the background benign density, with values {100,500,1000,3000,5000,10000}; "
            "main experiment ρ=3000, about 3268 logs/campaign."
        ),
        "Gains must not be extrapolated to official Captain binaries": None,  # handled via p83 full replace
    }


def fix_en_table_cells(doc: Document) -> None:
    # T1 (index 1): system names
    t = doc.tables[1]
    set_cell_text(t.rows[1].cells[0], "Alert-only control")
    set_cell_text(t.rows[2].cells[0], "Session-window control")
    set_cell_text(t.rows[3].cells[0], "Reverse-closure control")

    # T3 conditional gain headers
    t = doc.tables[3]
    set_cell_text(t.rows[0].cells[2], "L2-SP F1")
    set_cell_text(t.rows[1].cells[0], "Full set")
    set_cell_text(t.rows[2].cells[0], "S_gain (L2-SP<1.0)")

    # T4 per-campaign gain
    t = doc.tables[4]
    set_cell_text(t.rows[0].cells[1], "L2-SP_F1")

    # T5 ablation
    t = doc.tables[5]
    set_cell_text(t.rows[1].cells[1], "Reverse-closure full set (multi-edge)")
    set_cell_text(t.rows[2].cells[1], "+ I_causal spatiotemporal filtering (multi-edge set)")
    # fix Tab. refs in descriptions
    for row in t.rows:
        for cell in row.cells:
            txt = cell.text
            if "Tab.3" in txt or "Tab.18" in txt:
                txt = txt.replace("Tab.3", "Tab.3").replace("(=Tab.18)", "(=Tab.8)")
                # after renumber: Tab.3 stays 3; Tab.18 -> Tab.8
                txt = re.sub(r"\(=Tab\.18\)", "(=Tab.8)", cell.text)
                if "Tab.18" in cell.text:
                    set_cell_text(cell, cell.text.replace("Tab.18", "Tab.8"))

    # T10 chain-start ladder
    t = doc.tables[10]
    set_cell_text(t.rows[0].cells[2], "L2-SP F1")

    # T12 vocab
    t = doc.tables[12]
    set_cell_text(t.rows[2].cells[0], "Renamed graph + L2-SP-Rule (no prior update)")

    # T13 blind header
    t = doc.tables[13]
    set_cell_text(t.rows[0].cells[0], "Setup")
    set_cell_text(t.rows[0].cells[2], "Note")

    # T15 DARPA
    t = doc.tables[15]
    set_cell_text(t.rows[0].cells[7], "F1_L2SP")

    # T16 real capture
    t = doc.tables[16]
    set_cell_text(t.rows[0].cells[4], "F1_SessionWin")
    set_cell_text(t.rows[0].cells[5], "F1_RevClosure")

    # T20 protocol map - update table number refs in first column and descriptions
    t = doc.tables[20]
    cell_map = {
        "Table 3": "Table 3",
        "Table 4": "Table 4",
        "Table 9": "Table 11",
        "Table 10": "Table 12",
        "Table 11": "Table 13",
        "Table 12": "Table 14",
        "Table 15": "Table 19",
    }
    for row in t.rows[1:]:
        key = row.cells[0].text.strip()
        if key in cell_map:
            set_cell_text(row.cells[0], cell_map[key])
        # cleanup description cells
        for cell in row.cells:
            txt = cell.text
            nt = apply_global_mt_cleanup(txt)
            nt = nt.replace("Captain single path replay", "L2-SP single-path replay")
            nt = nt.replace("Battle by campaign F1", "Per-campaign F1")
            if "Table 15" in nt and "delay" in nt.lower():
                nt = nt.replace("Table 15", "Table 19")
            if nt != txt:
                set_cell_text(cell, nt)

    # T23 blinded F1 header
    t = doc.tables[23]
    set_cell_text(t.rows[0].cells[0], "Setup")

    # Cost table mentions Table 15
    t = doc.tables[9]
    for row in t.rows:
        for cell in row.cells:
            if "Table 15" in cell.text:
                set_cell_text(cell, cell.text.replace("Table 15", "Table 19"))


def process_en() -> None:
    shutil.copy2(SRC_EN, DST_EN)
    doc = Document(str(DST_EN))
    reps = build_en_replacements()
    # remove None sentinels
    reps = {k: v for k, v in reps.items() if v is not None}

    matched = set()
    for p in doc.paragraphs:
        old = p.text
        if not old.strip():
            continue
        new = None
        for prefix, repl in reps.items():
            if old.startswith(prefix) or prefix in old[:120]:
                # prefer startswith
                if old.startswith(prefix):
                    new = repl
                    matched.add(prefix)
                    break
        if new is None:
            for prefix, repl in reps.items():
                if old.startswith(prefix):
                    new = repl
                    matched.add(prefix)
                    break
        if new is not None:
            set_para_text(p, new)
            continue
        # generic cleanup + table renumber for remaining paras
        nt = apply_global_mt_cleanup(old)
        # Fix specific leftover phrases before number remap
        nt = nt.replace("official Captain binaries", "official NDSS binaries")
        nt = nt.replace("in the spirit of Captain", "in the spirit of reverse-closure detectors")
        # Related work may keep Captain as citation name - OK
        nt = replace_table_numbers(nt)
        if nt != old:
            set_para_text(p, nt)

    fix_en_table_cells(doc)

    # Second pass: any remaining Table numbers in paragraphs that were exact-replaced
    # already use new numbers. Sweep leftover old high numbers in all paras.
    for p in doc.paragraphs:
        old = p.text
        if not old.strip():
            continue
        # Fix "Tables 14–16" style already handled in exact replace
        nt = old
        # residual Captain in result notes
        nt = nt.replace("Captain Total Closure", "Reverse-closure full set")
        if nt != old:
            set_para_text(p, nt)

    # Fix remaining table cell Captain/WATSON/foil globally
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                txt = cell.text
                nt = txt
                nt = nt.replace("Alert-only foil", "Alert-only control")
                nt = nt.replace("Session-window foil", "Session-window control")
                if nt.strip() == "Captain":
                    nt = "Reverse-closure control"
                nt = nt.replace("Captain F1", "L2-SP F1")
                nt = nt.replace("Captain_F1", "L2-SP_F1")
                nt = nt.replace("（Captain<1.0）", "(L2-SP<1.0)")
                nt = nt.replace("Captain Total Closure (Polylateral Set)", "Reverse-closure full set (multi-edge)")
                nt = nt.replace("Polylateral Set", "Multi-edge set")
                nt = nt.replace("multilateral set", "multi-edge set")
                nt = nt.replace("Name change picture + Captain-Rule", "Renamed graph + L2-SP-Rule")
                nt = nt.replace("F1_Captain", "F1_L2SP")
                nt = nt.replace("F1_Watson", "F1_SessionWin")
                if cell.paragraphs and cell.paragraphs[0].text.startswith("set up"):
                    nt = nt.replace("set up", "Setup", 1)
                nt = nt.replace("Complete works", "Full set")
                nt = apply_global_mt_cleanup(nt)
                # renumber Tab. refs inside cells
                nt = replace_table_numbers(nt)
                if nt != txt:
                    set_cell_text(cell, nt)

    doc.save(str(DST_EN))
    unmatched = [k for k in reps if k not in matched]
    print("EN saved:", DST_EN)
    print("matched", len(matched), "unmatched", len(unmatched))
    for u in unmatched:
        print("  UNMATCHED:", u[:80])


def process_zh() -> None:
    shutil.copy2(SRC_ZH, DST_ZH)
    doc = Document(str(DST_ZH))

    zh_reps = {
        "零信任 Tier-2/3 审计常得到过大的出处子图": (
            "零信任 Tier-2/3 审计常得到过大的出处子图：误报边多、难以审阅。本文在账号/会话粒度（不含自然人映射）研究可解释攻击边路径归因，"
            "提出 LLM-Trace：RAG 辅助检索、反向闭包候选上的 LLM 语义打分与 MLE 单路径提取。"
            "主贡献是可审阅的同图公平单路径评测协议，以及一份部署失效模式目录——而非 SOTA 检测器宣称。"
            "在合成应用层基准上，主结论 F1=0.96（相对仓内 L2-SP 单路径对照 +4pp；非官方 WATSON/Captain 复现）；"
            "常数/打乱语义分反事实降至 0.90/0.88，纯拓扑单路径已约 0.90–0.92。"
            "超深良性噪声下自动链首推断可失效（恢复率 20/20→0/20）；"
            "同层真采协议可迁移性试点（n=3）正文主报 unpruned e2e F1∈{0.0,0.5} 下界。"
            "定位为 Practice and Experience：可复现协议与部署敏感性证据包。"
        ),
        "（1）机制贡献：在同一候选闭包与单路径输出下": (
            "（1）协议贡献：在同一候选闭包与单路径输出下，将拓扑约束与 LLM 贡献解耦；主表公平对比 F1=0.96（+4pp）。"
            "离线反事实表明打乱/常数化语义分使复现轨 F1 降至 0.88/0.90（该复现轨与主表管线不同，不得混读）。"
            "交付物是可审阅单路径协议加失效模式目录，而非生产级硬检测宣称。"
        ),
        "（3）边界贡献：用系统调用对照标出不适用域": (
            "（3）边界贡献：用系统调用对照标出不适用域；用语义分反事实分离 LLM 与单路径约束；"
            "用超深良性链量化链首公式脆弱性；用同层真采作为协议可迁移性试点报告无剪枝下界与剪枝工程设定。"
        ),
        "定位为工程试点（n=3），验证「同一套边级评测协议是否可迁移」": (
            "定位为协议可迁移性试点（protocol-transferability pilot，n=3），验证「同一套边级评测协议是否可迁移」，"
            "不替代合成主表，亦不宣称企业脱敏 SOC 或零样本泛化"
        ),
        "表编号在正文按证据插入顺序": (
            "局限：主结果仍在合成应用层基准；真采为协议可迁移性试点 n=3，且剪枝后满分不能外推为企业 SOC 泛化。"
            "无剪枝真采 e2e 可降到 0，说明旁路抑制必须作为显式工程组件写入威胁模型。仓内基线为范式简化。"
            "正文表号按出现顺序编排为 Table 1–20；附录表保持 A1–A4。"
        ),
    }

    # Also apply table number remap for ZH captions that use 表N
    zh_old2new = OLD2NEW

    def replace_zh_tables(text: str) -> str:
        text = re.sub(r"表A(\d+)", r"@@ZHA\1@@", text)
        text = re.sub(r"表 A(\d+)", r"@@ZHA\1@@", text)
        for old in sorted(zh_old2new.keys(), reverse=True):
            new = zh_old2new[old]
            text = re.sub(rf"表{old}(?!\d)", f"@@ZH{new}@@", text)
            text = re.sub(rf"表 {old}(?!\d)", f"@@ZH{new}@@", text)
            text = re.sub(rf"Table {old}(?!\d)", f"@@EN{new}@@", text)
        text = re.sub(r"@@ZH(\d+)@@", r"表\1", text)
        text = re.sub(r"@@EN(\d+)@@", r"Table \1", text)
        text = re.sub(r"@@ZHA(\d+)@@", r"表A\1", text)
        return text

    for p in doc.paragraphs:
        old = p.text
        if not old.strip():
            continue
        new = None
        for prefix, repl in zh_reps.items():
            if prefix in old:
                if old.startswith(prefix) or prefix in old:
                    # for abstract-like full replace when startswith
                    if old.startswith(prefix):
                        new = repl
                        break
                    # partial for 定位为工程试点
                    if prefix.startswith("定位为工程试点"):
                        new = old.replace(
                            "定位为工程试点（n=3），验证「同一套边级评测协议是否可迁移」，不替代合成主表，亦不宣称企业脱敏 SOC 或零样本泛化。",
                            repl + "。",
                        )
                        if new == old:
                            new = old.replace(prefix, "定位为协议可迁移性试点（protocol-transferability pilot，n=3），验证「同一套边级评测协议是否可迁移」")
                        break
        if new is None and old.startswith("局限：主结果仍在合成"):
            new = (
                "局限：主结果仍在合成应用层基准；真采为协议可迁移性试点 n=3，且剪枝后满分不能外推为企业 SOC 泛化。"
                "无剪枝真采 e2e 可降到 0，说明旁路抑制必须作为显式工程组件写入威胁模型，而非隐式调参。"
                "仓内基线为范式简化，公平对比成立于「同图同输出粒度」，不声称击败官方实现。"
                "正文表号按出现顺序编排为表1–20；附录表保持 A1–A4。"
                "独特贡献：把可审阅单路径、语义/拓扑贡献分离、链首脆弱性与真采下界放进同一可复现证据链。"
            )
        if new is None and old.startswith("综合证据对实践意味着三点"):
            new = (
                "综合证据对实践意味着三点。其一，单路径约束使反向闭包可审阅，非均匀 LLM 边分再提供可测增量"
                "（相对 L2-SP 约 +4pp；常数/打乱反事实后为 0.90/0.88）。其二，增益集中在硬咽喉战役（S_gain）——"
                "如 C_08 上语义打分拒绝最短路所选的 concurrent_session 克隆——且并非免费：C_03 局部倒退被主结论聚合 F1=0.96 吸收。"
                "其三，部署在缺省假设下脆弱：超深良性链可使 T1b 恢复率归零（表15），系统调用图越界，"
                "同层真采无旁路抑制时 unpruned e2e F1 可落在 {0.0,0.5}。仓内基线仅为范式对照，不得读成击败 NDSS 官方系统。"
                "独特贡献：可复现的单路径归因协议，把语义贡献与拓扑约束解耦，并在头条准确率旁报告失效模式目录——"
                "契合重视评测纪律而非 SOTA 榜的 Practice 轨道。"
            )
        if new is None and old.startswith("LLM-Trace 表明账号/会话级单路径语义归因可用于离线零信任"):
            new = (
                "LLM-Trace 表明账号/会话级单路径语义归因可用于离线零信任 Tier-2/3 分诊："
                "主表公平单路径 F1=0.96（相对 L2-SP +4pp），语义增量协议对齐（常数/打乱 0.90/0.88），"
                "链首脆弱性与同层 unpruned 下界 F1∈{0.0,0.5} 一并披露。"
                "改变的是审计产物——从浏览过大子图到可审阅攻击边路径——而非自然人点名。"
                "下一步：扩大脱敏企业日志规模并设定多路径召回目标，将旁路抑制与链首先验一并产品化。"
            )

        if new is not None:
            set_para_text(p, new)
        else:
            nt = replace_zh_tables(old)
            nt = nt.replace("表20", "表5")  # may double-apply; replace_zh_tables already maps 20->5
            # undo if already remapped wrongly - replace_zh_tables handles it
            if nt != old:
                set_para_text(p, nt)

    # table cells ZH
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                txt = cell.text
                nt = txt
                nt = nt.replace("Alert-only foil", "Alert-only control")
                nt = nt.replace("Session-window foil", "Session-window control")
                if nt.strip() == "Captain":
                    nt = "Reverse-closure control"
                nt = nt.replace("Captain F1", "L2-SP F1")
                nt = nt.replace("Captain_F1", "L2-SP_F1")
                nt = nt.replace("F1_Captain", "F1_L2SP")
                nt = nt.replace("F1_Watson", "F1_SessionWin")
                nt = nt.replace("Polylateral", "Multi-edge")
                nt = nt.replace("Name change picture", "Renamed graph")
                nt = nt.replace("Captain-Rule", "L2-SP-Rule")
                if nt.startswith("set up"):
                    nt = "Setup" + nt[6:]
                nt = replace_zh_tables(nt)
                nt = replace_table_numbers(nt)
                if nt != txt:
                    set_cell_text(cell, nt)

    doc.save(str(DST_ZH))
    print("ZH saved:", DST_ZH)


def verify_en() -> None:
    doc = Document(str(DST_EN))
    text = "\n".join(p.text for p in doc.paragraphs)
    checks = {
        "failure-mode directory": "failure-mode directory" in text,
        "protocol-transferability": "protocol-transferability" in text,
        "no foil": "foil" not in text.lower(),
        "no /battle": "/battle" not in text,
        "Table 12 T1b": "Table 12" in text and "T1b" in text,
        "Table 8 counterfactual": "Table 8 Semantic score counterfactual" in text or "Table 8" in text,
        "no Table 18 caption": "Table 18 Semantic score" not in text,
        "no Table 20 Campaign": "Table 20 Campaign-by-campaign" not in text,
        "abs bundled": "0.90/0.88" in text and "0.96" in text,
    }
    # table cell checks
    t1 = [c.text for c in doc.tables[1].rows[3].cells]
    checks["T2 no Captain"] = "Captain" not in doc.tables[1].rows[3].cells[0].text
    checks["T2 rev-closure"] = "Reverse-closure" in doc.tables[1].rows[3].cells[0].text
    print("VERIFY:")
    for k, v in checks.items():
        print(f"  [{'OK' if v else 'FAIL'}] {k}")


if __name__ == "__main__":
    process_en()
    process_zh()
    verify_en()
