# LLM-Trace

## 项目描述

给定终端日志的事件图、告警和起点，LLM-Trace 用大模型给候选边打分，再用确定性最短路径搜索选出一条可回查原始事件的路径。项目还包含一个 Text-to-SPL 原型，用来评估自然语言审计查询的生成效果。

[论文 PDF](ISPEC2026_LLM_Trace_Camera_Ready.pdf) · [DOI](https://doi.org/10.1007/978-981-92-7531-1_19) · [实现与实验细节](docs/TECHNICAL.md) · [离线复现](#离线复现)

## 论文

**LLM-Trace: Single-Path Semantic Attribution on Application-Layer Provenance Graphs for Zero-Trust Tier-2/3 Compliance Auditing**

Anda Wu（武安达，第一作者）、Yonggang Gong（龚永罡，通信作者）。ISPEC 2026，Springer LNCS 17296，365–383 页（论文集书目年份 2027）。[DBLP](https://dblp.dagstuhl.de/db/conf/ispec/ispec2026.html#WuG26)

## 实验结果

| 任务 | 结果 | 实验口径 |
| --- | --- | --- |
| 事件路径排序 | 边级 micro-F1 **0.92**，三种基线均为 **0.88** | 20 个合成场景，候选图和起点给定。2 个场景改善，18 个持平，置换检验 p ≈ 0.054 |
| Text-to-SPL | 完整提示 **455/500（91.0%）**，仅 schema **394/500（78.8%）** | 自建查询集上的首轮规则校验通过率 |

我负责合规规则检索和查询提示词设计，独立构建 500 条查询的评测集，用 vLLM 部署 Qwen2.5-7B 验证查询原型，并参与路径实验及论文撰写。路径结果来自历史模型分数的离线回放。

## 离线复现

在仓库根目录运行。主实验使用仓库中的冻结分数表，回放无需 GPU 或模型 API 密钥。每次运行使用新的 `--run-id`。

```sh
python -m pip install -r requirements.txt pytest
python -m pytest camera_ready/tests/ -q
python -m camera_ready.run_canonical --run-id replay-001 --mode synthetic-offline --noise-ratio 3000 --shuffle-trials 1000 --score-table camera_ready/artifacts/score_tables/binary-rho3000-from-legacy-20260908T0940/score_table.json
```

结果写入 `camera_ready/artifacts/runs/replay-001/results/`。`summary.json` 是各方法的汇总指标，`full_result.json` 可以检查每个场景的路径和置换结果。论文 LaTeX 源码在 [llncs_submit/main.tex](llncs_submit/main.tex)，审稿与修订细节见 [审稿记录](camera_ready/REVIEW_CLOSURE_AUDIT_ZH.md)。

## 代码入口

- [路径预测](camera_ready/canonical_prediction.py)和[对照实验](camera_ready/experiments.py)
- [数据说明](docs/DATASET_CARD.md)和[技术文档](docs/TECHNICAL.md)
- [论文 LaTeX](llncs_submit/main.tex)

## English

LLM-Trace ranks paths on a preconstructed provenance graph given an alert and a known start node. This repository contains the paper, offline score replay, and a separate Text-to-SPL evaluation. The results above are scoped to the reported benchmark settings.
