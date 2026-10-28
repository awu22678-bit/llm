# Codex 修改和思考总档案

归档日期：2026-09-09  
工作区：`F:/llm_trace_exp`  
目标：集中保存本轮论文审稿修改中可公开核查的判断依据、修改内容、实验边界、实际差异、工程证据和后续任务。

## 重要说明

本目录保存的是可审计的结论、理由、证据和决策记录，不包含模型不可验证的私有推理链。所有科学判断都应回到具体源文件、不可变运行、测试结果和 SHA-256，而不能仅依据对话中的“已完成”描述。

当前最重要的纠偏是：

> 纠正错误实现、撤回过强主张和建立可复现存档，不等于已经取得审稿人要求的新正向实证。

因此当前正式状态为：

- Reviewer 1.3：**部分实证解决**。时间窗候选范围已经测试，但原数据 `C_W=C_I`、`causal_drop=0`，实体过滤与 LLM 打分交互仍未正式验证。
- Reviewer 1.4：**历史错误结果已纠正，外部实证未闭环**。旧 100%/纯 RAG 解释已经撤回，但 schema-disjoint generation、可执行 denotation evaluation 和企业 schema 泛化仍未验证。
- Reviewer 2：路径代价已经改为 `-log(clip(p))`，主实验已重跑并有回归测试，属于完整代码和结果修复。

## 目录结构

### `00_总览与决策/`

保存核心判断文档：

- `R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md`：纠错闭环与实证闭环的区别、未完成项和最低验收条件。
- `R13_R14_SOL_DECISION_ZH.md`：5.6-sol 对 R1.3/R1.4 的高判断结论和 artifact—主张映射。
- `REVIEW_CLOSURE_AUDIT_ZH.md`：全部审稿意见逐项闭环状态。
- `REVISION_ANALYSIS_ZH.md`：论文与代码的整体修订分析。
- `HANDOFF_TO_5_6_SOL.md`：高判断任务交接和边界。

### `01_审稿回复/`

- `RESPONSE_TO_REVIEWERS_DRAFT.md`：当前英文逐条回复草稿。

### `02_代码和文稿修改diff/`

按 C001--C021 历史变更目录保存能够找到的 `.diff` 文件。这里记录实际修改行，而不是仅记录修改后的结论。没有 diff 的批次仍可通过 `04_历史变更manifest/` 和完整修订账本追踪。

### `03_实验与工程证据/`

- `R21/`：R1.3/R1.4 零 API 充分性审计的 manifest、manifest SHA 和完整结果 JSON。
- `C020/`：5.6-sol 高判断修改的 C020 manifest、测试摘要、XDV 构建摘要和关键 run 验证结果。

关键结果：

- R21 manifest SHA-256：`463794CBBD0C9EC43C8F2CC5A3753CB1D47DE4FFA90298F46CD5F83A7D0C378A`
- R21 payload SHA-256：`3DF6AAE3513F22EB3C8644A0B12F782C52D92FF5FCA48430A0324CA90ABE7BBD`
- C020 manifest SHA-256：`D108D593CBD0F102E4D3D7B640476DED50ABF9F175BBAA1E3809BB543AA202B4`
- 工程测试：53/53 通过；`PYTHONHASHSEED=1,7,42` 复核通过。
- TeX：17 页 XDV 源级构建通过；最终 PDF 仍受 `cmmi5.pfb` 缓存门禁影响。

### `04_历史变更manifest/`

按历史变更目录复制每一批次的 `MANIFEST.json` 和 `MANIFEST.sha256`。这些 manifest 是判断文件是否被覆盖、数字是否有来源以及某次修改是否可重建的主要入口。

### `05_当前论文快照/`

- `main.tex`：归档建立时的 camera-ready LaTeX 源文件快照。

该文件只是快照；后续正式编辑仍应在 `F:/llm_trace_exp/llncs_submit/main.tex` 中进行，并建立新的 C022+ 变更批次。

### `06_完整修订账本/`

- `REVISION_LEDGER.md`：从最初审计到 C021 的完整修改时间线、结果、哈希和证据目录。

## 推荐阅读顺序

C029 新增入口：`C029_AI论文风格Figure1重绘与验收.md`，记录 Figure 1 的设计依据、矢量产物、发布哈希和验收边界。

C030 新增入口：`C030_六项审稿问题全文读者自洽整合与验收.md`，记录 Review 1.1--1.5 与 Review 2 在正文中的实际落点、剩余证据缺口、工程验收与发布哈希。本轮没有新增实验或修改冻结结果。

1. `00_总览与决策/R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md`
2. `00_总览与决策/REVIEW_CLOSURE_AUDIT_ZH.md`
3. `00_总览与决策/R13_R14_SOL_DECISION_ZH.md`
4. `修改文件总览.md`
5. `01_审稿回复/RESPONSE_TO_REVIEWERS_DRAFT.md`
6. `06_完整修订账本/REVISION_LEDGER.md`
7. 根据账本中的 C 编号查看 `02_代码和文稿修改diff/` 与 `04_历史变更manifest/`。

## 后续更新规则

- 不覆盖历史 run，不删除失败或 superseded run。
- 每次论文、代码、结果或本目录发生实质更新，都建立新的 C 编号。
- 新数字必须绑定唯一 run、manifest、输入哈希和输出哈希。
- 机制 fixture、历史 replay、内部 stress test 和外部 benchmark 必须使用不同名称。
- 未满足实证验收条件时，只能写“已纠错”“部分解决”或“仍未验证”，不得写“完全解决”。
- 最终 PDF 必须在字体门禁解决后重新构建并逐页视觉检查，不能用 XDV 成功代替 PDF 完成。
