# Codex 任务压缩上下文

快照日期：2026-09-09  
工作区：`F:/llm_trace_exp`  
论文截止：2026-09-13  
论文：*LLM-Trace: Single-Path Semantic Attribution on Application-Layer Provenance Graphs for Zero-Trust Tier-2/3 Compliance Auditing*

## 1. 用户要求与工作纪律

- 所有修改必须有存档、manifest 和修订账本记录。
- 按审稿意见优先级推进实验；修改后必须工程自验证。
- 不得虚构数据、补写有利结果或把失败运行删除。
- 5.6-sol 用于高判断实验设计、科学结论和论文边界；Luna 只做测试、哈希、数字核对和扫描等机械任务。
- “纠错/撤回主张”与“获得新的正向实证”必须分开报告。
- 不得把机制 fixture、历史 replay 或同源 stress test 描述成外部 benchmark。

## 2. 当前最重要的真实结论

### Reviewer 1.3

状态：**部分实证解决，不是完全解决。**

- 已运行 $C_E/C_W/C_I$ 候选范围因子实验。
- 固定图、oracle start 下：Rule F1=0.88，LLM F1=0.92，增量 +0.04。
- 置换：$p_{C_E}=0.0759$，$p_{C_W/C_I}=0.0539$；不能声称统计显著。
- 原生成器 `causal_drop=0`，因此 $C_W=C_I$；只测试了时间窗范围恢复，没有测试实体过滤×LLM 交互。
- R21 entity fixture：$C_W=2818$、$C_I=2797$、`causal_drop=21`、truth recall=98/100，但无 LLM 分数，只是机制回归。
- legacy v1 指纹不含时间；假设 v2 需要 3,258 个 key，旧缓存直接命中 0。无重新评分不得复制旧分数。

完整解决需要：冻结实体过滤确实生效的数据、统一评分完整候选并集、prediction 无 GT、报告 $C_W$ 与 $C_I$ 的 LLM-control 交互量、多个预声明 seed，并统一时间 prompt/key 设计。

### Reviewer 1.4

状态：**历史错误已纠正，跨 schema 外部实证未闭环。**

- 旧 500/500 中 45 个 hard SQL 成功依赖读取 `ground_truth_logic` 后触发 JOIN repair。
- Baseline 2 是 Full prototype，不是纯 RAG。
- 首轮 Full：455/500=91.0%；hard：105/150=70.0%；stress：64/75=85.3%。
- GT-free 结果只是 archived-code replay，不是新 generation。
- Main Full $t=0$ SQL 205 条：130 weak pass + 45 seeded-empty + 18 missing-table harness failure + 12 complex skip。
- Stress Full $t=0$ SQL 26/26 skip。
- 两个错误简单负对照均被 weak oracle 接受，因此 SQLite 字段不是 denotation accuracy。
- 仓库没有冻结未见 schema、可执行数据库和 expected denotations，不能声称 schema-disjoint 或企业泛化。

完整解决需要：prompt 开发前冻结未见 schema，generation/repair 全程禁止 GT，真实数据库执行，gold denotation，分开报告 syntax/execution/denotation，以及匹配的 schema-only、纯 RAG、Full 对照。

### Reviewer 2

状态：**完全代码修复。**

- 旧 `-log(1-p)` 方向错误。
- 当前为 `-log(clip(p,1e-5,1-1e-5))`；高分对应低代价。
- NaN、Inf、越界输入 fail closed。
- 主实验已重跑；当前主结果 0.92 vs 0.88，不再使用旧 0.96。

## 3. 其他审稿意见状态

- R1.1 企业日志：只完成主张收缩；没有企业外部验证。
- R1.2 F1=0：保留 P2/P4 崩溃并降级为 failure-mode diagnostic；没有估计真实失败频率。
- R1.5 分析员负担：删除节省时间/认知负担主张；没有用户研究。

## 4. 关键文件

- 论文：`F:/llm_trace_exp/llncs_submit/main.tex`
- 审稿回复：`F:/llm_trace_exp/camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md`
- 全部修改与思考：`F:/llm_trace_exp/codex修改和思考/README.md`
- 实证闭环现实检查：`F:/llm_trace_exp/camera_ready/R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md`
- 5.6-sol 结论：`F:/llm_trace_exp/camera_ready/R13_R14_SOL_DECISION_ZH.md`
- 闭环审计：`F:/llm_trace_exp/camera_ready/REVIEW_CLOSURE_AUDIT_ZH.md`
- 修订分析：`F:/llm_trace_exp/camera_ready/REVISION_ANALYSIS_ZH.md`
- 修订账本：`F:/llm_trace_exp/.codex_backups/llm_trace_camera_ready/20260908T083917_P0/REVISION_LEDGER.md`

## 5. 关键不可变运行与哈希

- R1.3：`r13-factorial-full-20260909T1300`
  - manifest：`162E7EB73D606CD3B15696BC910CC99F873706D2DA7B2A1336690501E249C11E`
- R1.4 strict：`r14-strict-audit-20260909T1330`
  - manifest：`E37B4CEE0A9B6FE453FCA9DA48B17CA015A0633EC870A0C08ED89FE06809FB1D`
- R1.4 GT-free replay：`r14-strict-audit-gtfree-20260909T1430`
  - manifest：`CC26567A3F13CCB26248690DF8AD050B05A4690D1807D26DA52F6A8531E5AA04`
- 边界审计：`r16-boundary-audit-20260909T1600`
  - manifest：`1B562885692E468D4A27CF593D47A42F26E5BC7906E39E61F325FDBC8F2104FF`
- 充分性审计：`r21-sol-sufficiency-20260909T1720`
  - manifest：`463794CBBD0C9EC43C8F2CC5A3753CB1D47DE4FFA90298F46CD5F83A7D0C378A`
  - payload：`3DF6AAE3513F22EB3C8644A0B12F782C52D92FF5FCA48430A0324CA90ABE7BBD`
  - API calls：0

R20 是错误定义的早期诊断，原样保留并标记 superseded；论文不得引用。

## 6. 工程状态

- 完整测试：53/53 passed。
- `PYTHONHASHSEED=1,7,42` 均通过。
- R13/R14/R14-GT-free/R16/R21 run 均通过不可变目录验证。
- C020：45/45 payload 哈希一致。
- TeX 已生成 17 页 XDV；fatal、undefined、overfull、duplicate label、unresolved reference 均为 0。
- 存在 underfull 警告。
- 最终 PDF 尚未完成：离线 TeX 缓存缺少 `cmmi5.pfb`。

Python：`C:/Users/w1827/AppData/Local/Temp/llm_trace_exp_codex_20260909/Scripts/python.exe`  
PYTHONPATH：`F:/llm_trace_exp;F:/llm_trace_exp/4.4`

## 7. 下一步优先级

1. P0：解决 `cmmi5.pfb`，生成最终 PDF 并逐页视觉检查。
2. P1：如果允许重新评分，优先完成 R1.3 实体过滤有效的预声明全因子实验。
3. P2：R1.4 只有在已有冻结 schema、数据库和 gold queries 时才补外部实验；否则进一步降级 Text-to-SPL。
4. R1.1/R1.2/R1.5 不得用临时伪企业数据或非正式用户实验包装完成。

## 8. 恢复任务时的禁止事项

- 不覆盖或删除 C009--C023、R13/R14/R16/R21 或 superseded R20。
- 不把 R21 fixture 写成正式性能结果。
- 不把 GT-free replay 写成新 generation。
- 不把 weak oracle 写成 denotation accuracy。
- 不声称所有审稿意见已经完全解决。
- 未经明确授权不运行产生费用的外部模型/API。
- 新修改必须使用新的 C 编号、pre/post、manifest 和 ledger 条目。
