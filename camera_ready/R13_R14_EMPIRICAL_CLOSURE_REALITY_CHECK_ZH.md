# R1.3 / R1.4 实证闭环现实检查与后续决策

日期：2026-09-09  
状态：项目内部决策记录，不是论文实验结果  
关联证据：`r13-factorial-full-20260909T1300`、`r14-strict-audit-20260909T1330`、`r14-strict-audit-gtfree-20260909T1430`、`r16-boundary-audit-20260909T1600`、`r21-sol-sufficiency-20260909T1720`

## 一、必须纠正的项目表述

此前对“修复”的使用不够严格，把以下两类工作混在了一起：

1. **纠错与证据治理**：发现旧实现、旧指标或旧主张不成立；重算能够重算的结果；撤回过强结论；建立测试、manifest 和主张—证据映射。
2. **正向实证闭环**：用满足审稿问题的新数据和新实验，直接验证原来缺失的科学命题。

本轮较长时间完成的主要是第一类工作，并为第二类工作建立了可复现基础。它不是无效工作，但也不能被称为 R1.3 和 R1.4 的完整实证修复。项目后续不得再把“错误已纠正”“口径已收缩”自动等同于“审稿意见已完全解决”。

## 二、此前工作实际完成了什么

### 2.1 R1.3：完成了条件性因子实验和预测边界治理

已经完成：

- 将候选范围拆为完整反向闭包 $C_E$、告警时间窗范围 $C_W$ 和部署实体过滤范围 $C_I$。
- 预测器显式接收预选候选边，避免内部再次隐式应用 $I_{causal}$。
- 对缺失语义指纹 fail closed，不使用默认分数补齐。
- 对三个范围分别运行相同的单路径控制、冻结 LLM 分数和 1,000 次范围内置换。
- 完整闭包的 2,905 个 legacy v1 指纹均有冻结分数覆盖。
- 结果显示 Rule F1=0.88、LLM F1=0.92；$C_E$ 与 $C_W/C_I$ 的条件性增量均为 +0.04。
- 将结果限制为固定预构图、oracle start 下的 conditional downstream ranking。

这些工作回答了：恢复时间窗外候选边后，当前 benchmark 上的 +0.04 条件性差值是否改变。它没有回答实体过滤与 LLM 打分的交互。

### 2.2 R1.4：完成了旧 100% 结果的拆解和评价器审计

已经完成：

- 发现历史 500/500 中有 45 个 hard SQL 案例在代码读取 `ground_truth_logic` 后才触发 JOIN repair。
- 确认 Baseline 2 同时包含 schema、检索规则、硬约束和 JOIN 模板，应称为 Full prototype，而不是纯 RAG。
- 将首轮 repository-validator 结果重算为 Full 455/500（91.0%）、hard 105/150（70.0%）、stress 64/75（85.3%）。
- 增加无 GT、零 API 的 archived-code replay，并明确它不是新 generation 或独立 benchmark。
- 将 205 个 main Full $t=0$ SQL 行拆成 130 weak-witness pass、45 seeded-empty、18 missing-table harness failure 和 12 complex skip；stress 的 26 个 SQL 行全部 skip。
- 两个明确遗漏目标谓词的简单负对照均被 weak oracle 接受，因此不再把 SQLite 字段解释为 denotation accuracy。
- 撤回 500/500、纯 RAG、跨企业 schema 和公共 benchmark 可比性主张。

这些工作证明了旧 100% 结论为什么不成立，并修复了结果解释；它没有产生新的跨 schema 正向泛化证据。

## 三、为什么当前仍不能标记为“完全解决”

### 3.1 R1.3 的剩余实证缺口

原始生成器上：

```text
C_W = C_I
causal_drop = 0
```

因此实体过滤没有删除任何原始候选边。即使 $C_E/C_W/C_I$ 表中三个范围结果相同，也不能据此声称实体过滤已与语义排序解耦。

R21 的 entity-disconnect fixture 得到 $C_W=2818$、$C_I=2797$、`causal_drop=21` 和事后 truth-edge recall 98/100，但该 fixture：

- 是人工机制扰动；
- 不使用 LLM 分数；
- 不来自部署分布抽样；
- 不能估计 filter-by-LLM interaction。

它只能证明实体谓词在 anchor 被断开时确实会执行，不能作为数据集级性能结果。

此外，legacy v1 指纹不含时间，单边 prompt 显示时间，而冻结 batch scorer 不含时间。假设迁移到时间敏感 v2，需要 3,258 个新 key，旧缓存直接命中为 0。没有完整重新评分时，不得复制 v1 分数到 v2 并称为重跑。

### 3.2 R1.4 的剩余实证缺口

当前仓库只有同源构造的 SQL/Splunk schema，main 与 stress 使用相同的两个 schema 类型；输入不包含：

- 冻结且在 prompt 开发前未见的 schema；
- 可执行数据库实例；
- expected result sets 或可靠 denotation labels；
- 独立生成的外部测试集。

因此当前结果不能证明：

- 独立 generation reproducibility；
- schema-disjoint generalization；
- enterprise-schema generalization；
- execution/denotation accuracy；
- 纯 RAG 相对于 schema-only 的独立增益。

在同一批数据上重复调用 API 不能补齐上述缺口，只会产生新的同源结果。

## 四、完整解决的最低验收条件

### 4.1 R1.3 完整实证验收条件

只有同时满足以下条件，才允许把 R1.3 标记为“完整实证解决”：

1. 在模型评分前冻结新的候选图、campaign、seed 和分析计划。
2. 测试数据中必须自然出现或按预声明、与最终得分无关的规则生成足量 entity-disjoint 候选边，使 $C_W\neq C_I$ 且 `causal_drop>0`。
3. 生成和候选选择不得根据 LLM 得分、最终路径或有利结果回调调整。
4. 对所有实验范围所需候选边统一评分；不得只评分 $C_I$ 后为其他范围补默认值。
5. prediction 接口继续不接收 GT，候选缺分数继续 fail closed。
6. 同时报告 $C_E/C_W/C_I$ 的候选规模、删除数量、truth-edge recall、各控制方法与 LLM 的路径指标。
7. 报告实体过滤交互量：

   $$
   (LLM-Control)_{C_I}-(LLM-Control)_{C_W}.
   $$

8. 使用多个预声明 seed/campaign block，并给出置换结果或置信区间；不因结果不利而删除运行。
9. 明确选择并贯彻时间设计：
   - 若时间属于 $p(e)$ 的语义输入，启用时间敏感 key 并完整重新评分；
   - 若时间仅由候选过滤处理，从全部语义 prompt 中移除时间，并正式定义 $p(e)$ 为时间有效性条件下的非时间语义兼容度。
10. 新运行必须使用唯一 run ID、不可变 manifest、输入/代码/输出哈希，并与论文数字绑定。

### 4.2 R1.4 完整实证验收条件

只有同时满足以下条件，才允许把 R1.4 标记为“跨 schema/可复现性已解决”：

1. 在 prompt/RAG 规则调整前冻结 schema-disjoint 测试集。
2. 测试 schema、问题和 gold query 不参与 prompt 或 repair 规则开发。
3. generation 和 repair 全程不得访问 `ground_truth_logic`、gold SQL/SPL、expected predicates 或由答案构造的 hint。
4. SQL 至少具有可执行数据库实例和 gold denotation；predicted query 与 gold query 的结果集按预声明规则比较。
5. 将 syntax validity、execution success 和 denotation accuracy 分开报告。
6. 对照必须匹配，仅改变检索信息：schema-only、schema+retrieved rule（纯 RAG）、Full prototype 分开。
7. first-attempt 为主指标；若报告 repair，repair 只能接收解析器/执行器错误，不得接收答案信息。
8. 对 Splunk 若没有可执行后端，只能报告语法/结构诊断，不能与 SQL denotation 合并。
9. 发布或完整封存 schema、数据库、问题、gold query、prompt、retrieval output、生成结果、失败案例和环境。
10. 结果必须在未见 schema 上报告；同 schema 的模板改写不能命名为 schema-disjoint benchmark。

## 五、截止日前的优先级决策

截至 2026-09-13 camera-ready 截止日，建议按以下顺序投入：

1. **P0：完成最终 PDF 构建和视觉检查。** 当前只有 17 页 XDV，`cmmi5.pfb` 字体缓存仍是发布门禁。
2. **P1：优先完成 R1.3 的实体过滤有效全因子实验。** 该问题直接关系论文核心方法论，收益高于继续增加解释性文字。
3. **P2：仅在已有冻结 schema、数据库和 gold queries 时补 R1.4 外部实验。** 若这些资源不存在，不得仓促制造同源“小 benchmark”。
4. **P2 备选：进一步降级 Text-to-SPL。** 如果无法满足 R1.4 的最低条件，应将该部分降为 appendix/prototype diagnostic，并从摘要、贡献列表和结论中移除性能性表述。
5. R1.1、R1.2、R1.5 所需的独立企业 captures、大规模鲁棒性评估和分析员用户研究，不应通过伪企业数据或临时非正式实验包装完成。

## 六、项目状态的唯一允许表述

当前允许的状态说明是：

> R1.3 已完成预测边界纠错、候选范围因子实验和时间窗混杂检查，但实体过滤与 LLM 打分交互仍缺正式实证；状态为“部分实证解决”。R1.4 已撤回并纠正历史 100%/纯 RAG 结果，完成 GT repair 与弱 oracle 审计，但跨 schema generation 和 denotation 泛化仍未验证；状态为“错误已纠正，外部实证未闭环”。

当前禁止的状态说明包括：

- “R1.3 已完全解耦上游过滤”；
- “R1.4 已证明跨企业 schema 可复现”；
- “无 GT replay 等价于新的无 GT generation”；
- “entity fixture 是正式性能实验”；
- “SQLite weak witness 是 denotation accuracy”；
- “全部审稿意见已经完整解决”。

## 七、已有工作的价值与责任边界

此前工作建立了继续实验所需的可信基础：修正算法方向、移除标签泄漏、统一主结果、冻结候选分数、明确 GT repair、暴露 oracle 缺陷、建立测试和不可变存档。这些工作避免在错误结果上继续追加实验，也防止把缺失证据包装成成功结果。

但项目必须承认：这些成果主要属于纠错、止血和证据治理，不等于审稿人所要求的新外部证据。后续评价进度时，应分别报告“实现纠错完成度”“主张治理完成度”和“正向实证完成度”，不能只给出一个笼统的“已修复”。
