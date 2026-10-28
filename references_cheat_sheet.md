# LLM-Trace 参考文献极速卡（v36）

目标：Rebuttal / 改稿时能 20 秒说清「它干什么 · 吃什么 · 本文借/箔/挡」。
禁止叙事：打败官方 Captain/WATSON 二进制。
主结论边界：同图范式 foil（Session-window / L2-SP）；in-repo 简化重现。

角色只选一：`借算法` | `对照箔` | `边界证` | `支撑件` | `会场锚` | `浅引`

---

## 阅读顺序（约 2h）

1. A：`[3]→[2]→[11]→[20]→[5]+[7]`（1h）
2. B：`[18][19]→[12][13]→[26][27]→扫[14-16]`（1h）
3. C：只对 Related Work 半句，不开 PDF

---

## A 级（必深）

### [3] Captain — NDSS 2025
- 痛点：规则僵 / 漏报，需自适应 provenance 检测
- 输入：内核级出处图 + 告警
- 方法：梯度规则 + GNN；告警后依赖边反向扩展形成高召回候选
- 输出：检测/追溯向可疑结构（闭包量大）
- 本文角色：`借算法`（reverse-BFS 候选闭包）+ 范式上 L2-SP 为`对照箔`
- 本文用法：借闭包生成 C_E；以 LLM 零样本软分替代 GNN 训练；输出压到单路径
- 攻击面：官方=检测栈+专用训练；本文=应用层合规定责、事后单路径；非官方二进制对打
- 一句：借它的反向闭包候选，不借它的官方分数与 GNN 栈。

### [2] WATSON — NDSS 2021（文中 session-window 抽象）
- 痛点：审计图节点爆炸
- 输入：系统审计/会话上下文
- 方法：会话窗内上下文语义聚合 → 高阶行为抽象节点
- 输出：降噪后的抽象行为图
- 本文角色：`对照箔`（Session-window foil）
- 本文用法：说明宽窗抽象在咽喉 hub 易注入良性边；同图比范式，非官方复现比分
- 攻击面：勿把仓内 Session foil 说成官方 WATSON 指标
- 一句：行为打包降噪；咽喉处易缠线 → Session foil。

### [11] CamFlow — OSDI 2018
- 痛点：应用层日志易不完整/不可信
- 输入：Linux LSM syscall（read/write/execve 等）
- 方法：全系统 provenance 捕获
- 输出：内核因果图
- 本文角色：`边界证`
- 本文用法：论证抽象层不同（无账号/审批/DB SQL 业务语义）；§5.9 语义稀疏边界
- 攻击面：「为何不直接比 CamFlow 系」→ 数据层与任务层不同
- 一句：内核抓边，没有 4A/合规业务语义。

### [20] NoDoze — NDSS 2019
- 痛点：告警疲劳
- 输入：provenance 告警与图上下文
- 方法：稀有度/传播等自动分诊
- 输出：告警优先级/减噪
- 本文角色：`对照箔`（任务差）/ `边界证`
- 本文用法：分诊 ≠ 攻击边单路径定责；勿混 triage 指标与 path F1
- 攻击面：被问「为何不做 NoDoze」→ 目标函数不同
- 一句：减疲劳，不产出可审单链。
- EN锁：They optimize alert triage score distributions, whereas LLM-Trace optimizes post-closure single-path edge attribution for offline reviewability.

### [5] DIN-SQL — NeurIPS 2023
- 痛点：NL→SQL 易错
- 输入：自然语言 + schema
- 方法：分解 in-context + 自校正
- 输出：SQL
- 本文角色：`借算法`（编译思想）
- 本文用法：Text-to-SPL + ESR 可执行校验；再接闭包与剪枝
- 攻击面：纯 Text-to-SQL 无图剪枝闭环
- 一句：会编译纠错，但不管出处图单路径。

### [7] RAG — NeurIPS 2020
- 痛点：参数记忆不够 / 易幻觉
- 输入：查询 + 外部知识库
- 方法：检索增强生成
- 输出：带依据的生成
- 本文角色：`借算法`
- 本文用法：RAG 注入合规字段映射，支撑跨源可执行 join
- 攻击面：RAG≠端到端定责；必须接 SPL 校验与剪枝
- 一句：用检索钉字段，不靠模型死记日志 schema。

---

## B 级（会防守）

### [12] HOLMES — S&P 2019
- 痛点：APT 实时关联难
- 输入：可疑信息流 / 告警
- 方法：可疑信息流相关
- 输出：APT 检测关联
- 本文角色：`边界证`
- 一句：信息流相关检测，不是 NL 合规定责单链。

### [13] POIROT — S&P 2019
- 痛点：攻击模式与图对齐
- 输入：provenance 图 + 攻击模式
- 方法：模式-图对齐
- 输出：对齐的攻击证据子结构
- 本文角色：`边界证`
- 一句：TTP 对齐出子图，不压缩为可审单路径。

### [18] ThreaTrace — S&P 2022
- 痛点：野外威胁检测与追踪
- 输入：provenance 图
- 方法：图学习 / GNN
- 输出：威胁检测与追踪
- 本文角色：`对照箔`（为何不用 GNN）
- 一句：依赖历史图训练；跨源合规字段零样本弱。

### [19] ShadeWatcher — S&P 2022
- 痛点：审计记录上的威胁分析
- 输入：系统审计
- 方法：推荐式引导分析
- 输出：威胁分析建议
- 本文角色：`边界证` / `对照箔`
- 一句：推荐式分析，不是闭包后 LLM 边级单路径。

### [26] UNICORN — NDSS 2020
- 痛点：APT 运行时检测
- 输入：运行时 provenance
- 方法：provenance-based detector；反向追踪谱系近亲
- 本文角色：`借算法`（范式引用）
- 一句：与 Captain 同属 reverse-tracing 谱系。

### [27] PrioTracker — EuroSys 2020
- 痛点：实用 provenance 追踪
- 输入：provenance
- 方法：半监督等实用追踪
- 本文角色：`借算法`（范式引用）
- 一句：方法段与 Captain 并列的反向追溯近亲。

### [14] Kairos / [15] ProvDetector / [16] MORSE
- 痛点：图上异常 / 细粒度检测 / 告警分诊
- 输入：provenance 图
- 方法：异常检测与 triage
- 本文角色：`边界证`
- 一句：异常分或分诊 ≠ 可审阅 blame chain。
- EN锁（MORSE/NoDoze 共用）：They optimize alert triage score distributions, whereas LLM-Trace optimizes post-closure single-path edge attribution for offline reviewability.

### [17] StreamSpot — ACSAC 2016
- 输入：流式异构系统图
- 方法：流式异常检测
- 本文角色：`边界证`
- 一句：系统/会话中心异常，不做攻击边定责。

### [21] RapSheet — NDSS 2020
- 方法：provenance + 关联挖掘抗威胁
- 本文角色：`边界证`
- 一句：关联挖掘，不是 NL→可执行检索→单路径。

---

## C 级（半句锚）

| 编号 | 名字 | 角色 | 半句 |
|------|------|------|------|
| [1] | NIST ZTA | 支撑件 | 零信任语境 |
| [4] | CSUR LLM-Security | 浅引 | LLM 安全综述定位 |
| [6] | Seq2SQL | 浅引 | Text-to-SQL 早期线 |
| [8] | Sigma | 支撑件 | Alert-only / LotL 下界规则格式 |
| [9] | ATT&CK | 支撑件 | 威胁语言与 LotL 叙事 |
| [10] | DARPA TC | 支撑件 | 公开 provenance 数据语境；§5.9 |
| [22] | Prompt log parsing | 浅引 | LLM 日志解析 |
| [23] | LogGPT | 浅引 | LLM 日志异常；缺图剪枝闭环 |
| [24] | SAQL | 浅引 | 流式安全查询语言 |
| [25] | DeepLog | 支撑件 | 日志深度学习异常经典锚 |
| [28][29][30] | ISPEC 近邻 | 会场锚 | 同会实践向；非主基线 |

---

## 归包（按本文管线，勿按出身）

```
借算法:  [3][26][27] 闭包谱系；[5][7] 编译与检索
对照箔:  [2] Session；[3]→L2-SP 范式；[18][19] GNN；[20] 分诊
边界证:  [11][12][13][14-17][21] 内核/子图/异常任务差
支撑/浅引/会场: [1][4][6][8-10][22-25][28-30]
```

包级共同点（只记这个）：
1. 内核/图异常包：多 syscall、子图或分数、少 NL 意图与单链。
2. 追溯包：高召回闭包/GNN/分诊；审阅负担或训练依赖。
3. LLM/编译包：懂日志或 SQL，缺「可执行校验 + 闭包后单路径」贯通。

---

## Rebuttal 防守（固定口径）

**Q1：为何不跑官方 Captain/WATSON 源码比指标？**  
WATSON/Captain 原文多在内核 syscall provenance；本文是含账户/策略的应用层合规日志，抽象层不同。仓内以相同图范式做简化重现（Session-window / reverse-closure / L2-SP foil），保证同图拓扑与语义对照；不声称击败官方二进制。同层真采协议迁移试点（n=5，Table 17）同时报告无剪枝裸跑下界（unpruned e2e F1∈{0.0,0.44,0.5,0.67}），将旁路抑制规则列为显式工程组件而非隐式调参；该试点不替代合成主表、不宣称 SOC 可部署。

**Q2：为何不用 GNN（如 ThreaTrace）？**  
GNN 依赖历史图结构训练，对未见跨源合规字段泛化弱；LLM+RAG 可零样本利用命令客体/审批等文本语义，离线定责场景可解释性与工程闭环（SPL 校验→闭包→单路径）更直接。

**Q3：和 NoDoze/MORSE 什么关系？**  
They optimize alert triage score distributions, whereas LLM-Trace optimizes post-closure single-path edge attribution for offline reviewability. 指标与目标函数不可混读。

**Q4：是不是 Text-to-SQL + Dijkstra？**  
Text-to-SPL+RAG/ESR 仅为可执行检索前端（辅助）；核心贡献是闭包后百边级 LLM 语义剪枝与 MLE 单路径归因，并用同图反事实（constant/shuffle）隔离语义增量。

---

## Cursor Prompt 模板

**场景1 — 重写 Related Work（Captain/WATSON）**  
`@references_cheat_sheet.md` 按【对照箔】【借算法】重写 Related Work 中 Captain [3] 与 WATSON [2] 对比段。冷酷学术英文：借用 Captain 反向闭包范式，输出强制单路径，LLM 语义打分替代 GNN 训练；禁止“优于官方二进制/击败原文”。

**场景2 — 官方二进制可比性质疑**  
`@references_cheat_sheet.md` 审稿人问：“The baseline Captain is a simplified reimplementation. Why not compare with the official Captain binary on NDSS dataset?” 按 Q1 写 4 句 Rebuttal：抽象层不同、同图 in-repo foil 控变量、Pilot 无剪枝下界、Practice & Experience 定位。

**场景3 — 新颖性=Text-to-SQL？**  
`@references_cheat_sheet.md` 审稿人问：“Your system looks like Text-to-SQL + Dijkstra. Where is the novelty?” 按 [5][7] 与 Q4 回复：Text-to-SPL 降权为前端；核心是闭包后 LLM 语义剪枝与 MLE 单路径归因。

**短句**  
`@references_cheat_sheet.md` 用冷酷学术英文写 2 句：沿用 Captain 反向闭包做候选，LLM 语义软分替代全闭包输出，FP 压到单路径；角色=借算法；禁止优于官方二进制。
