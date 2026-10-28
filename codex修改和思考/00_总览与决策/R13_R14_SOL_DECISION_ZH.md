# R1.3 / R1.4 高判断结论（5.6-sol）

日期：2026-09-09  
绑定运行：`camera_ready/artifacts/runs/r21-sol-sufficiency-20260909T1720/`  
manifest SHA-256：`463794CBBD0C9EC43C8F2CC5A3753CB1D47DE4FFA90298F46CD5F83A7D0C378A`

## 总结论

R1.3 只能定为“部分实证解决”。原 `C_E/C_W/C_I` 表在固定预构图和 oracle start
下支持条件性下游排名结论；因为原数据 `causal_drop=0`、`C_W=C_I`，它实际只检验了
恢复时间窗外候选边，并没有检验实体过滤与 LLM 打分的交互。R1.4 已足以撤回旧
`500/500` 和纯 RAG/跨 schema 主张，但不足以证明独立生成复现、schema 泛化或
denotation accuracy。此次不调用模型、不消耗 API token，也不制造不能闭环的新结果。

## R1.3 决策

### 可以保留的证据

- `r13-factorial-full-20260909T1300`：在固定图、oracle start 下，`C_E` 与 `C_W`
  都得到 Rule F1=0.88、LLM F1=0.92；因此恢复时间窗外边没有改变该 benchmark-local
  的条件性差值。
- 预测接口显式接收 preselected edges，没有 GT 参数，缺分数 fail closed。

### 不允许继续强化的地方

- 原 `C_W=C_I`，所以不能写“实体过滤已解耦”或“上游过滤混杂已完全解决”。
- legacy v1 指纹不含时间。当前完整闭包的 2,905 个 v1 keys 中，162 个合并了多个
  prompt 时间对，涉及 521 个边出现；163 个合并了多个时间差。
- 假设的 time-sensitive v2 会产生 3,258 个 keys，legacy cache 命中 0 个。因此修改
  fingerprint 的决定是 `NO_GO_WITHOUT_RESCORING`。禁止把 v1 分数复制到 v2 key 后称为重跑。

### 新增 fixture 的严格角色

`r21` 对每个 alert 只基于干净观测字段确定性选择一个候选源节点，再将该节点的
`user/src/dst` 改为互不相交的 fixture 值。选择函数不接收 truth 或 semantic scores。
在该机制回归中，20 个被选边均被过滤；`C_W` 为 2,818 edges，`C_I` 为 2,797，
`causal_drop=21`。事后评估的 truth-edge recall 为 0.98（98/100）。

这些数字只能证明实体谓词在人工断联时会执行、而且可能改变候选召回；fixture 没有
LLM 分数，也不是从部署分布抽样，不能写入论文作为数据集级性能或 filter-by-LLM
交互结果。真正的实体过滤因子实验需要预先声明的、自然出现的 entity-disjoint 候选边，
在提示/指纹冻结后重新评分，再独立报告各层 recall 和排名结果。

## R1.4 决策

### 当前材料足以回答什么

- 严格首轮审计足以排除由 GT 触发的后续 JOIN repair，并把旧 100% 改为
  Full 455/500（91.0%）、hard 105/150（70.0%）、stress 64/75（85.3%）。
- `t=0` 的代码生成调用本身不接收 GT；但 91.0% 的 `overall_valid` 仍包含
  repository GT predicate validator，因此它只能叫 repository-local validator pass rate。
- 无 GT replay 只重放 archived `generated_code_t0`；它是 evaluator-boundary check，
  不是新的生成，也不是独立 benchmark。

### SQLite oracle 审计

Main Full 的 205 个 `t=0` SQL 行分解为：

- 130 个 weak seeded-witness pass；
- 45 个 seeded empty result；该结果本身不能证明查询语义错误；
- 18 个 harness failure：simple 分支没有创建 `bastion_log`，出现
  `no such table: bastion_log`；
- 12 个 complex skip。

Stress Full 的 26 个 `t=0` SQL 行全部是 complex skip。两个明确遗漏目标谓词的简单
负控都被 weak oracle 接受；一个错误笛卡尔 JOIN 与一个参考 JOIN 都被 complex 分支
跳过。因此该字段既不是 execution accuracy 的统一估计，也不是 denotation accuracy。

### 新 benchmark / API 重跑决策

仓库只有自建 SQL/Splunk 两类 schema，main 与 stress 使用相同 schema；输入没有可执行
数据库实例或 expected result sets。故结论为：

- `NO_GO_NO_FROZEN_UNSEEN_SCHEMA_OR_EXPECTED_DENOTATIONS_IN_REPOSITORY`；
- 不把现有行重新拆分后命名为 schema-disjoint；
- 不在同一数据上花费 API token 重跑来制造“独立复现”，因为这不能补齐 schema 与
  evaluator 缺口。

最强可提交措辞是：旧 100% 已撤回；报告首轮 repository-validator diagnostics 与无 GT
历史重放，并明确独立 schema-disjoint generation、execution/denotation evaluation 仍未完成。

## Artifact—主张映射

| 主张 | 唯一证据 |
|---|---|
| 固定图上的 `C_E/C_W` 条件性 +0.04 | `r13-factorial-full-20260909T1300` |
| 原数据 `causal_drop=0`、`C_W=C_I` | `r13-factorial-full-20260909T1300` 与 `r16-boundary-audit-20260909T1600` |
| v2 时间指纹 0 cache coverage / no-go | `r21-sol-sufficiency-20260909T1720` |
| entity-disconnect 仅为机制 fixture | `r21-sol-sufficiency-20260909T1720` |
| Text-to-SPL 首轮 91.0% / stress 85.3% | `r14-strict-audit-20260909T1330` |
| 无 GT 历史重放 77.6% / 71.9% | `r14-strict-audit-gtfree-20260909T1430` |
| SQLite 130/45/18/12 与 stress 26 skips | `r21-sol-sufficiency-20260909T1720` |

`r20-sol-sufficiency-20260909T1700` 是保留的 superseded 诊断：它曾用逐边时间差计算
`C_W`，不等价于正式 alert-relative allowed-node 定义。其 manifest/payload 保持不变，
旁路说明见 `camera_ready/artifacts/runs/r20-sol-sufficiency-20260909T1700-SUPERSEDED.md`。
论文不得引用 `r20`。

## 交给 Luna 的纯机械验收清单

1. 运行全套 unittest，记录总数、失败数和 Python 版本；不重新设计实验。
2. 在 `PYTHONHASHSEED=1,7,42` 下各跑 `test_review_sufficiency`，比较关键 JSON 字段。
3. 对 `r13/r14/r14-gtfree/r16/r21` 执行 `verify_run_directory`。
4. 校验 `r21` manifest SHA-256 和 payload SHA-256，确认 `api_calls=0`。
5. 逐项 grep `main.tex` 与回复信：不得出现“entity filter fully isolated”、新 100%、
   schema-disjoint success、denotation accuracy 或把 replay 写成 generation。
6. 核对论文只引用 `r21`，不引用 superseded `r20`。
7. 核对 `main.tex` 的 205=130+45+18+12、stress SQL 26=26 skips。
8. 尝试 TeX 源级构建并扫描 fatal、undefined、unresolved、duplicate label、overfull；
   若仍缺 `cmmi5.pfb`，只报告 XDV/日志状态，不声称 PDF 完成。
9. 不改 C009 PDF，不改 C009--C019 历史归档，不运行付费模型/API。
