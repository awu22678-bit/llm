# ISPEC 2026 审稿意见闭环审计

审计日期：2026-09-09  
审计对象：提交原稿、当前 `main.tex`、camera-ready draft PDF、实现代码、不可变实验产物、回复信与修订台账。

## 1. 总结论

六条核心审稿意见均已在论文正文和回复信中得到明确回应，没有遗漏。但“已经回应”不等于“已经用新实验完全解决”：

- 论文/回复层面：6/6 已闭环。
- 算法与工程层面：Review 2 的路径代价错误已完全修复、重跑并测试。
- 证据层面：Review 1 的五条意见均已通过撤回过强结论、纠正指标、补充条件性实验或明确限制得到诚实处理；其中企业外部验证、扩大真实捕获、全因子隔离、跨 schema 公共基准和分析员用户研究仍未完成。
- 因此，当前论文可以主张的是“固定候选图与 oracle start 下的条件性下游排名结果”，不能主张企业泛化、端到端检测、统计显著、100% Text-to-SPL 或降低分析员负担。

## 2. 逐条闭环矩阵

| 审稿意见 | 原稿问题 | 当前措施 | 证据 | 闭环等级 | 仍缺什么 |
|---|---|---|---|---|---|
| R1.1 缺少真实企业日志 | 将 n=5 mini-range 描述为 real-capture protocol transfer | 摘要、实验映射、mini-range、局限和结论均降级为“两段 capture 上的失败模式诊断”；披露建图使用标注 | `main.tex` 32, 51, 153, 360--362, 399, 406--408 | 回应完成，实证未解决 | 独立企业 SOC provenance captures、独立标注与预注册评估 |
| R1.2 F1=0 崩溃与鲁棒性 | 小样本中完整崩溃，但原稿仍有恢复/迁移措辞 | 保留 P2 unpruned F1=0 与 P4 rule-pruned F1=0；不估计失败频率、不报告鲁棒性 | `main.tex` 360--381 | 回应完成，鲁棒性未证明 | 更多独立 capture、失效频率/置信区间、按攻击类型分层 |
| R1.3 分数反事实未解耦上游过滤 | constant/shuffle 被表述为隔离 LLM 总贡献 | 改为 conditional downstream ranking；新增完整闭包 $C_E$、时间窗 $C_W$、部署过滤 $C_I$ 三范围因子；明确原数据 causal_drop=0、$C_W=C_I$，故只回答时间窗范围恢复；v2 时间 key 因 0 cache coverage 决定不改 | `r13-factorial-full-20260909T1300`；`r21-sol-sufficiency-20260909T1720` | 部分实证解决 | 预声明、自然 entity-disjoint 且重新评分的数据；graph builder × filter × scorer 全因子实验 |
| R1.4 100% ESR/RAG 不可复现 | 500/500 中 45 条依赖读取 GT 的 JOIN 修复；检索实现与文稿不一致 | 删除 100% 主张；仅报 t=0：455/500=91.0%，hard=70.0%；stress 64/75=85.3%；新增无 GT 历史代码规则重放；SQLite 字段拆成 130 weak pass/45 seeded-empty/18 harness failure/12 skip，stress SQL 26/26 skip | `r14-strict-audit-20260909T1330`；`r14-strict-audit-gtfree-20260909T1430`；`r21-sol-sufficiency-20260909T1720` | 错误结果已纠正，泛化未解决 | schema-disjoint 公共/冻结测试集、禁止 GT 的新生成与 repair、expected denotations、公开输入输出 |
| R1.5 分析员负担未验证 | 用候选边压缩和 30--45 分钟背景暗示用户收益 | 删除时间/认知负担/决策质量结论；只保留 140.9→5 边的输出基数事实，并明确不是用户效益证据 | `main.tex` 340, 399, 408 | 主张撤回，回应完成 | 受控用户研究：时间、正确率、置信校准、漏报、NASA-TLX/主观负担 |
| R2 路径代价方向错误 | `-log(1-p)` 在最短路中偏好低 p | 改为 `-log(clip(p))`，eps=1e-5；越界/NaN/Inf fail closed；全部主表重跑 | `engine_llm_trace_44.py` 649--663；`main.tex` 101--110；7 个公式/路径测试 | 完全解决 | 无；提交时须保留“旧式错误、当前已修复”的透明说明 |

闭环等级含义：

- “完全解决”：错误代码、论文描述、实验结果和测试均一致。
- “回应完成，实证未解决”：camera-ready 已诚实收窄或撤回主张，但缺失证据不能靠文字补齐。
- “部分实证解决”：新增实验回答了更窄问题，原审稿人指出的端到端问题仍需更完整设计。

## 3. 当前可辩护的中心结论

在 20 个合成 campaign、预构造事件依赖图、固定 alert-relative/entity filter、oracle chain start、相同五边单路径输出与确定性 tie-break 下：

- Uniform、Topology-HubPenalty、EventTypeIP-Rule：micro-F1 均为 0.88，TP=88、FP=12、FN=12。
- 冻结二元 LLM judgments：micro-F1=0.92，TP=92、FP=8、FN=8。
- campaign 级比较：2 wins、18 ties、0 losses；改进集中于 C_04 和 C_05。
- 1,000 次同 campaign 分数置换：均值 0.88818；53/1,000 达到或超过 0.92；plus-one 单侧经验 p=0.053946。

因此 +0.04 是 benchmark-local、conditional effect estimate；在 alpha=0.05 下不显著。绝大部分候选边压缩来自“只输出一条路径”，而不是 LLM 分数本身。

候选范围因子进一步表明：在当前固定图和 oracle start 中，从时间窗范围恢复到完整闭包不改变 +0.04；由于 $C_W=C_I$，该结果没有检验 entity-anchor 真正删边。5.6-sol 的迁移门禁确认 hypothetical time-sensitive v2 需要 3,258 个 keys 且 legacy 命中为 0，因此不修改 v1 key、不复制分数；未来若采用 v2 必须完整重新评分。

## 4. 工程与证据自验证

- 2026-09-09 从仓库根目录实跑：53/53 tests passed；包含候选范围精确接口、冻结路径回放、严格 Text-to-SPL 指标、无 GT 重放、指纹时间迁移门禁、实体断联机制 fixture、SQLite oracle 范围和文稿数字绑定测试。
- 概率代价：覆盖方向、严格单调、0/1 边界、越界、NaN/Inf、Dijkstra 选择和负对数乘积等价性。
- 标签隔离：预测 API 不接收 ground truth；监督字段、缺失端点和离线分数缺失均 fail closed；lookback 为 alert-relative 3,600 秒。
- 确定性：测试插入顺序、节点重命名和不同 `PYTHONHASHSEED`。
- 核心不可变运行目录包括 canonical path run、R13 candidate-scope factorial、R14 strict Text-to-SPL audit、R14 no-GT replay、R16 boundary audit 和 R21 sufficiency audit；均须在最终机械验收中重新校验。R21 manifest SHA-256 为 `463794CBBD0C9EC43C8F2CC5A3753CB1D47DE4FFA90298F46CD5F83A7D0C378A`。
- R13 factorial manifest SHA-256 为 `162E7EB73D606CD3B15696BC910CC99F873706D2DA7B2A1336690501E249C11E`；R14 strict manifest SHA-256 为 `E37B4CEE0A9B6FE453FCA9DA48B17CA015A0633EC870A0C08ED89FE06809FB1D`；R14 no-GT manifest SHA-256 为 `CC26567A3F13CCB26248690DF8AD050B05A4690D1807D26DA52F6A8531E5AA04`。
- R1.3/R1.4 机械边界审计 manifest SHA-256 为 `1B562885692E468D4A27CF593D47A42F26E5BC7906E39E61F325FDBC8F2104FF`；该产物不产生新模型结果，仅记录时间指纹、监督字段、GT 调用点和既有运行指标。
- C009 PDF 仍保持不可变；当前 `main.tex` 已含 R13/R14/C014 增量，不能再声称与 C009 源字节一致。
- 当前 draft PDF 与 C009 存档字节一致；16 页，未加密，SHA-256 为 `B78BEC5893108BA340659351CF81CE9ABA1D8124C31768C3C19375794643E34D`。
- C009 编译日志扫描无 overfull、fatal、undefined control sequence、未解析引用/文献命中；16 页已全部渲染并留档。
- 当前 Tectonic 源级复核达到 `main.xdv` 17 页并无 source-level fatal/unresolved 命中；PDF 输出仍因离线环境缺少 `cmmi5.pfb` 失败，C009 PDF 未被替换。旧 PDF 的视觉审计不代表当前源已通过最终版面审计。

## 5. 新发现的记录偏差

`RESPONSE_TO_REVIEWERS_DRAFT.md`、`REVISION_ANALYSIS_ZH.md` 和本审计文件曾保留早期 34/35/42/44/46 的测试数字；当前根目录实跑为 53/53，C020 将封存本轮代码、测试、构建日志和 R21 证据。C009--C019 历史目录保持不可变；当前源的最终 PDF/页数仍需独立构建门禁。

## 6. 提交前优先级

### P0：必须在 camera-ready 提交前完成

1. 补真实作者姓名、单位、邮箱与 ORCID；当前 PDF 仍为 `Anonymous Author(s)`。
2. 根据组委会后续邮件核对 LNCS 页数、版权、作者顺序、版权表和上传入口。
3. 人工/程序化核验 33 条参考文献的题名、作者、年份、卷期页码、DOI/URL；当前只验证了编号闭合，不等于外部元数据正确。
4. 决定代码和不可变产物是否公开；只有获得稳定 URL 和许可证后才能写入论文。

### P1：如果截止前已有真实且合规的数据才做

1. 独立企业 capture 或至少独立于当前两段窗口的外部数据。
2. 严格 label-free 建图与 chain-start，不能沿用 annotation-assisted adapter。
3. schema-disjoint Text-to-SPL 测试，生成/修复阶段禁止访问 GT。

若没有现成授权、冻结数据和足够时间，不应为追求“补实验”临时制造类企业数据。维持窄结论比加入不可审计的新数字更安全。

### P2：后续版本的系统性实验

1. graph builder × candidate filter × semantic scorer 因子设计。
2. 多路径/并行攻击的 bounded k-path 评估。
3. 分数校准或 length-normalized objective。
4. 分析员交叉用户研究。
5. prompt-injection/red-team 与只读最小权限执行验证。

## 7. 提交时禁止恢复的旧说法

不得恢复 `F1=0.96`、`RAG ESR=100%`、DARPA 外部实验、自动 chain-start 成功、API/本地延迟比较、企业 SOC 泛化、统计显著或降低分析员负担等旧结论。冻结的 0.12/0.88 是二元 ranking scores，不是校准概率或 MLE 证据。

## 8. 当前进度定位

研究内容已达到“可提交的诚实 camera-ready 内容候选”，不是“所有科学缺口均已完成”。当前主要风险已从算法错误和证据混用，转为可控的行政、构建和范围风险。5.6-sol 已完成 R1.3 实体删边机制与时间迁移门禁、R1.4 schema/SQLite 充分性复核；下一步只把 C020 交给 Luna 做纯机械验收，并由负责人完成作者/会务/引用/发布信息和最终版面门禁，不再扩大论文主张。
