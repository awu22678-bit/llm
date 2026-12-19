# LLM-Trace

同一个外传告警可能牵出几条并发会话。它们的操作顺序一样，归档的文件或所属会话却不同。LLM-Trace 从已有的事件依赖图出发，让模型判断哪些事件边更有可能相关，再用确定性最短路选出一条从已知起点到告警的路径。每条入选边都能回查原事件。

[论文与 DOI](#论文) · [技术难点](#技术难点) · [离线复现](#离线复现) · [English](#english)

## 项目描述

LLM-Trace 是面向终端安全合规审计的研究原型，包含事件溯源与自然语言查询两项工作。

| 流程 | 输入 | 输出 |
| --- | --- | --- |
| 事件路径排序 | 预构建的事件图、告警、已知起点和候选边分数 | 一条可回查原始事件的路径 |
| 自然语言查询 | 审计问题、日志字段和检索到的合规规则 | SPL 查询与规则校验结果 |

[论文作者定稿](ISPEC2026_LLM_Trace_Camera_Ready.pdf) · [开始复现](#离线复现) · [技术文档](docs/TECHNICAL.md)

## 论文

**LLM-Trace: Single-Path Semantic Attribution on Application-Layer Provenance Graphs for Zero-Trust Tier-2/3 Compliance Auditing**

**Anda Wu（武安达，第一作者）**，Yonggang Gong（龚永罡，通信作者）。ISPEC 2026，Springer LNCS 17296，365–383 页，论文集书目年份 2027。

**DOI** [10.1007/978-981-92-7531-1_19](https://doi.org/10.1007/978-981-92-7531-1_19) · [作者定稿 PDF](ISPEC2026_LLM_Trace_Camera_Ready.pdf) · [DBLP 书目](https://dblp.dagstuhl.de/db/conf/ispec/ispec2026.html#WuG26)

## 我的工作

我负责合规规则检索和 Text-to-SPL 提示词设计，独立构建了 500 条自然语言审计查询的离线评测集，并用 vLLM 本地部署 Qwen2.5-7B 验证查询原型。我也参与了合成场景、候选路径和基线实验的设计与运行，负责论文主体写作及结果核对。路径主实验回放历史模型的冻结分数，和 Qwen 本地部署、查询评测分别统计。

## 实验结果

| 评测 | 结果 | 验证条件 |
| --- | --- | --- |
| 路径边识别 | Micro-F1 **0.92**，三个基线均为 **0.88** | 20 个合成场景，固定候选图、已知起点和单路径约束。2 胜、18 平，置换检验 p ≈ 0.054 |
| Text-to-SPL | 完整提示 **455/500（91.0%）**，仅 schema **394/500（78.8%）** | 自建查询集上首轮输出通过规则校验的比例 |

## 系统架构

~~~mermaid
flowchart LR
    A["事件图、告警与已知起点"] --> B["候选边与冻结 LLM 分数"] --> C["确定性最短路"] --> D["一条事件路径"]
    E["自然语言审计问题"] --> F["检索规则与组织字段上下文"] --> G["生成 SPL"] --> H["规则校验"]
~~~

路径主实验使用历史模型的冻结分数。Qwen2.5-7B 与 vLLM 用于验证查询原型。

## 技术难点

### 两条路径的动作一样，模型凭什么选对归档事件？

合成场景 C04 有两条动作序列一样的路径，规则基线选中了另一会话的归档事件。把两条路径放回同一张冻结分数表逐边比较，只有进入归档事件的那条边分数不同，正确路径对应 **0.88**，规则选中的路径对应 **0.12**。最终正确边数从 **3/5** 变为 **5/5**。可以在 [逐场景结果](camera_ready/artifacts/runs/synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000/results/full_result.json) 里对照路径节点和标注边。

最短路取的是代价最小的路径，分数到代价的转换写反就会优先选低分边。定稿用 `-ln(clip(p))`，两种分数分别对应约 `0.128` 和 `2.120`。裁剪保证分数为 0 或 1 时仍得到有限代价。[路径预测](camera_ready/canonical_prediction.py) · [代价回归测试](camera_ready/tests/test_probability_cost.py)

### 怎样知道增益来自边打分？

如果按人工标注的攻击时间窗预先筛图，预测阶段可能间接拿到答案。实现用告警时间做回看窗，预测入口检查图中的监督字段，标注边留到评估阶段使用。实验明确给定起点。等权、拓扑枢纽惩罚、事件类型与 IP 规则三种基线和 LLM 共用候选图、起点、单路径约束和搜索逻辑。[预测边界测试](camera_ready/tests/test_label_free_prediction.py) · [对照实验代码](camera_ready/experiments.py)

在相同条件下，20 个合成场景的边级 Micro-F1 是 **0.92 对 0.88**，增益来自 2 个场景，其余 18 个持平。把各场景的分数重新分配给候选边，置换 1,000 次，53 次达到或超过 0.92，经验 **p ≈ 0.054**，高于 0.05。这个实验回答的是已知图和起点时的选路问题。[实验汇总](camera_ready/artifacts/runs/synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000/results/summary.json)

### 查询能跑出来，如何判断它答对了？

以“查询财务部已锁定账号”为例，模型需要同时拿到字段定义和规则，才能把部门与锁定状态都写进过滤条件。完整提示同时包含 schema、检索规则、约束和条件触发的 JOIN 提示。在自建 500 条查询上，schema-only 的首轮规则校验通过 **394 条（78.8%）**，完整提示通过 **455 条（91.0%）**。

旧结果还算入了 45 条读取参考逻辑后才触发 JOIN 修复的样本。定稿按首次输出重新统计，并把完整提示的收益按整组配置报告。这个通过率衡量的是项目内规则校验下的表现，跨 schema 的执行正确率需要另测。[查询评测修订记录](camera_ready/R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md)

## 离线复现

在仓库根目录运行。主实验使用仓库中的冻结分数表，回放无需 GPU 或模型 API 密钥。每次运行使用新的 `--run-id`。

```sh
python -m pip install -r requirements.txt pytest
python -m pytest camera_ready/tests/ -q
python -m camera_ready.run_canonical --run-id replay-001 --mode synthetic-offline --noise-ratio 3000 --shuffle-trials 1000 --score-table camera_ready/artifacts/score_tables/binary-rho3000-from-legacy-20260908T0940/score_table.json
```

结果写入 `camera_ready/artifacts/runs/replay-001/results/`。`summary.json` 是各方法的汇总指标，`full_result.json` 可以检查每个场景的路径和置换结果。论文 LaTeX 源码在 [llncs_submit/main.tex](llncs_submit/main.tex)，审稿与修订细节见 [审稿记录](camera_ready/REVIEW_CLOSURE_AUDIT_ZH.md)。

## 仓库导航与使用范围

| 入口 | 用途 |
| --- | --- |
| [数据说明](docs/DATASET_CARD.md) | 查看合成场景的构成和适用范围 |
| [路径预测](camera_ready/canonical_prediction.py) | 查看冻结分数如何用于路径选择 |
| [对照实验](camera_ready/experiments.py) | 查看基线、结果聚合与置换检验 |
| [LaTeX 源稿](llncs_submit/main.tex) | 阅读论文原稿 |

路径结果适用于公开描述的合成基准条件。跨系统查询、真实业务表现和分析员使用收益需要单独验证。

## English

LLM-Trace ranks paths on a preconstructed application-layer provenance graph. Given an alert and an explicit start node, frozen LLM judgments score candidate edges. Deterministic shortest-path search then returns one traceable path. The offline replay reached edge-level micro-F1 of 0.92 versus 0.88 for three matched baselines on 20 synthetic scenarios (two wins, 18 ties; permutation p ≈ 0.054).

As first author, I worked on policy retrieval, Text-to-SPL prompting, and the path-ranking experiments. I built a 500-query evaluation set and deployed Qwen2.5-7B with vLLM to test the query prototype. The complete prompt passed the repository validator on 455 of 500 first attempts.
