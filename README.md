# LLM-Trace

一次外传告警背后可能连着多条堡垒机、代理和数据库会话。两条路径的操作顺序可以完全相同，差别只在归档节点属于哪条会话、处理了哪个对象。LLM-Trace 研究的是：**在事件图、告警和起点都给定时，模型看过边两端的事件后，能不能帮分析员选出更值得核查的一条路径？**

**武安达第一作者 · ISPEC 2026 · 365–383 页**

[论文 DOI 10.1007/978-981-92-7531-1_19](https://doi.org/10.1007/978-981-92-7531-1_19) · [DBLP 书目](https://dblp.dagstuhl.de/db/conf/ispec/ispec2026.html#WuG26) · [论文 PDF（作者定稿）](docs/paper/LLM-Trace-ISPEC2026-camera-ready.pdf)

## 我做的工作

我是论文第一作者，负责合规规则检索和 Text-to-SPL 提示词的设计，使用 vLLM 本地部署过 Qwen2.5-7B，独立构建了 500 条自然语言查询的评测基准。我也参与了合成场景、反向闭包与路径对照实验，整理实验图表并逐项核对论文中的数字。主实验用的是历史 DeepSeek 兼容接口生成的冻结分数，本地 Qwen 部署是原型验证经历，两者分开报告。

## 三个技术难点

- **模型得分能不能真的改变路径？** 场景 C04 的两条候选路径都有相同的六类事件，规则基线却选到了另一会话的归档节点。比较两条路径可见，只有进入归档节点的一条边分数不同。模型选择的路径在这条边上取 0.88，规则选中的路径取 0.12，其余四条边的对应分数相同。把分数转成 `-ln(p)` 后，总代价从约 6.6165 降到 4.6240。这个变化能用复现包里的分数表逐边核对。
- **RAG 给了模型什么？** 日志字段和合规规则取决于系统。比如“查询财务部已锁定账号”要同时约束部门和状态，工单编号不能代替状态。我的实现按目标 schema 选规则，将规则和字段表交给模型。代码走关键词 Top-1 和字符二元组回退。附带的 CLI 可以对照同一个问题在两种模式下收到的上下文。
- **怎样知道收益来自模型？** 所有方法都只输出一条路径，且共用图、告警、显式起点和搜索流程；再在每个场景内打乱模型分数。这样可以把“只看一条路径省下多少候选边”和“模型是否选对了边”分别量化。查询侧也重新核对了旧稿的 100%：其中 45 个样本在查看参考逻辑后触发 JOIN 修复，最终论文改报首轮规则通过率 **455/500（91.0%）**。

[技术复盘](docs/TECHNICAL.md)展开每项难点的代码、数据和判断依据。[用户使用说明书](docs/USER_GUIDE.md)给出了从安装到复现的步骤。复现包的两条入口均可离线运行，无需 API 密钥、GPU、Splunk 或真实日志。

## 快速开始

从本目录运行以下命令。推荐 Python 3.11–3.14，交付验证使用 Python 3.14。Windows 终端能通过 `python -X utf8` 正确输出中文。

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s camera_ready/tests
python -m camera_ready.run_canonical --run-id first-selfcheck
python -X utf8 -m camera_ready.policy_context --target sql --intent "查询财务部已锁定账号" --mode full
```

自检会写入 `camera_ready/artifacts/runs/first-selfcheck/`，其中包含预测路径、指标和校验清单。RAG 示例输出 JSON。将 `--mode full` 换成 `--mode schema-only` 可对比无检索规则的提示。示例停在提示组装阶段，历史查询生成结果见技术文档。

## 复现主实验

```sh
python -m camera_ready.run_canonical --run-id replay-rho3000 --mode synthetic-offline --noise-ratio 3000 --shuffle-trials 1000 --score-table camera_ready/artifacts/score_tables/binary-rho3000-from-legacy-20260908T0940/score_table.json
```

运行 ID 必须唯一。结果写到 `camera_ready/artifacts/runs/replay-rho3000/results/`。用 `summary.json` 对照[历史汇总](docs/reference-summary.json)，用 `full_result.json` 检查每个样本结果、置换统计与 `api_calls`。想先试跑可用 `--shuffle-trials 10` 和另一个运行 ID，置换统计随次数变化。随包分数表仅覆盖此基准配置。

| 方法 | 边级 Micro-F1 | TP / FP / FN |
| --- | ---: | ---: |
| 等权、拓扑枢纽惩罚、事件类型与 IP 规则（各自） | 0.88 | 88 / 12 / 12 |
| LLM 冻结二元分数 | 0.92 | 92 / 8 / 8 |

20 个合成场景中，LLM 相对规则基线赢 2 场、持平 18 场。1,000 次场景内分数置换中，53 次达到或超过 0.92，单侧经验 `p ≈ 0.054`，高于 0.05。该结果适用于固定图、固定告警及预先提供起点的基准设定。企业环境效果、自动发现起点、节省分析员时间均有待独立验证。

## 阅读代码

| 位置 | 用途 |
| --- | --- |
| [4.4/generate_dataset.py](4.4/generate_dataset.py) | 从固定随机种子和事件模板构建合成图 |
| [4.4/engine_llm_trace_44.py](4.4/engine_llm_trace_44.py) | 反向闭包、候选过滤、语义指纹和边代价 |
| [camera_ready/canonical_prediction.py](camera_ready/canonical_prediction.py) | 用离线分数和确定性 Dijkstra 输出一条路径 |
| [camera_ready/experiments.py](camera_ready/experiments.py) | 匹配基线、分数置换、场景级聚合 |
| [camera_ready/policy_context.py](camera_ready/policy_context.py) | 对照查询原型的规则检索与上下文组装 |
| [技术文档](docs/TECHNICAL.md) | LLM 与 RAG 的职责、实现过程、实验解读和验证方案 |
| [用户使用说明书](docs/USER_GUIDE.md) | 安装、离线演示、查看输出、故障排查 |
| [V1.0 原系统使用说明书（脱敏 PDF）](docs/paper/Terminal-Compliance-V1.0-User-Manual-redacted.pdf) | 登记系统的 Web 操作流程 |
| [复试与软件著作权说明](docs/SOFTWARE_COPYRIGHT.md) | 正式登记信息、V1.0 原始说明书索引、项目关系和个人分工 |

软件著作权对应《基于AI赋能终端安全合规检查系统 V1.0》，登记号为 `2026SR0911879`，著作权人为北京工商大学。当前仓库提供相关研究的 LLM-Trace 离线复现入口，V1.0 使用说明书对应原 Web 系统。合成事件中的命令作为日志文本处理。代码和数据的公开再分发以项目权利人的授权为准。
