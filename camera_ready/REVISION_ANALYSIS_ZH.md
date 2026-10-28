# ISPEC 2026 论文修改总分析

## 一、总判断

这篇论文现在最需要保住的不是旧稿中的 0.96、100% 或“降低分析员负担”等强结论，而是一个可被代码、不可变结果和反事实实验共同支持的窄结论：

在预先构造的合成事件依赖图、固定告警、oracle chain start 和相同标签隔离过滤结果上，冻结的二元 LLM 判断把单路径 micro-F1 从三个确定性控制的 0.88 提高到 0.92。新增的候选范围因子实验在完整反向闭包 $C_E$、仅时间窗 $C_W$ 和部署过滤 $C_I$ 上都得到 0.88/0.92，差分中的差分为 0；但当前生成器没有任何 entity-anchor 过滤删除，故实际只有 $C_E$ 与 $C_W$ 两种不同范围。它只回答固定图上的时间窗恢复，不能写成实体过滤已解耦。改进只发生在 2 个 campaign，其余 18 个持平；1,000 次置换的 $p_{C_E}=0.0759$、$p_{C_I}=0.0539$，不能称为统计显著结果。

这个结论仍有研究价值，因为它把“单路径约束带来的巨大压缩”和“语义分数内容带来的额外 4 个百分点”分开了。但它不能被扩写为端到端检测、企业泛化、真实 SOC 有效性、Text-to-SPL 跨 schema 100% 成功或分析员时间下降。

## 二、修改优先级与处理结果

| 优先级 | 问题 | 事实判断 | 已采取措施 | 当前状态 |
|---|---|---|---|---|
| P0 | 路径代价方向错误 | 审稿人 2 正确；旧式 -log(1-p) 会偏好低分边 | 改为 -log(clip(p))，补充边界与非法输入检查，重跑主实验 | 已完成并验证 |
| P0 | 预测阶段使用真值时间范围 | 旧过滤使用完整攻击链时间范围，构成标签泄漏 | 改为告警相对 3,600 秒 lookback；预测接口不接收 GT；监督字段 fail closed | 已完成并验证 |
| P0 | 主结果与旧缓存/旧引擎混用 | 旧 0.94/0.96 来自不同缓存和 refine 路径 | 建立冻结 0.12/0.88 分数表和唯一 canonical runner；主结果统一为 0.92 vs 0.88 | 已完成并验证 |
| P1 | 反事实不能隔离上游过滤 | 审稿意见成立；单一 $I_{causal}$ 置换只能回答固定候选图内的分数作用 | 新增 $C_E/C_W/C_I$ 候选范围因子；完整闭包 2,905 个指纹 100% 覆盖；显式传入预选边、报告候选召回、差分中的差分和三组 1,000 次置换（$p_{C_E}=0.0759$、$p_{C_I}=0.0539$） | 已完成；固定生成器下差分=0，端到端仍未证明 |
| P1 | 真实试验 n=5 且含 F1=0 | 实际是两段 capture 上的五个场景重标，不是五个独立样本；建图还使用标注 | 降级为 failure-mode diagnostic；披露依赖性和标注辅助；保留 P2/P4 崩溃 | 已完成；企业泛化仍未解决 |
| P1 | Text-to-SPL 100% | 500/500 依赖 45 次由 ground_truth_logic 触发的 JOIN 修复；实现不是 BM25+vector Top-k；Full baseline 还含硬约束和 JOIN 模板 | 新增严格离线审计：schema-only 首轮 88.0/93.5/50.0/78.8%，Full 首轮 100/100/70/91%；压力集 64/75=85.3%；语法、谓词、SQLite oracle 分开报告；明确同一两类 schema，不能称公开或 schema-disjoint benchmark | 已完成并验证 |
| P1 | 分析员负担结论 | 没有用户研究，旧 30--45 分钟比较无可比性 | 删除时间节省、认知负担和实用性实证结论；只保留输出边数变化 | 已完成 |
| P1 | DARPA 外部实验 | 所谓 DARPA 脚本调用的是合成生成器，没有 DARPA 记录 | 删除整个 DARPA 实证表和外部有效性结论，并在局限中保留审计说明 | 已完成 |
| P2 | 自动 chain start | 旧实现使用 benchmark 特定 ID/后缀和旧真值时间范围 | 删除自动起点正向结果；主实验明确为 oracle-start upper bound | 已完成；部署起点仍待研究 |
| P2 | 本地模型与延迟表 | 使用不同缓存和旧引擎，不能与新 0.92 主结果配对 | 删除旧后端/延迟表；规定未来重跑必须冻结候选、prompt、归一化、硬件与缓存 | 已完成 |
| P2 | 安全边界 | 命令、路径和检索文本可能由攻击者控制并进入 prompt | 增加结构化序列化、指令/数据分离、转义、prompt injection 测试和最小权限要求 | 已写入局限，尚未实证 |

## 三、逐条审稿意见的公允判断

### Review 1.1：缺少真实企业日志

判断：完全成立。目前不能用 Docker mini-range 替代企业 SOC 数据。最诚实的定稿方式是缩小结论，而不是把两段 capture 包装成 n=5 独立验证。

措施：摘要、实验、讨论和结论均明确不存在企业泛化证据；mini-range 只用于展示失败类型。若提交前无法获得合规授权的独立企业数据，不应临时拼接一个“类企业”数据集并称外部验证。

残余风险：实际 SOC 中语义 margin 可能为零、为负或更不稳定。该风险无法通过文字消除。

### Review 1.2：真实试验完整崩溃

判断：完全成立。F1=0 不是偶然噪声可以带过，而是单路径锁定错误短路和规则剪枝失效的具体证据。

措施：保留两个崩溃：P2 的 unpruned F1=0，P4 的 rule-pruned F1=0；不再用 4/5 恢复来宣称鲁棒性，也不估计崩溃频率。

残余风险：由于场景相关且只有两段 capture，无法计算有意义的置信区间或部署失败率。

### Review 1.3：LLM 贡献没有与过滤完全解耦

判断：部分成立。固定 $I_{causal}$ 后的 constant/shuffle 能隔离“候选图内分数分配”的作用，但不能隔离建图、closure、过滤和召回；需要真正改变上游候选范围。

措施：把贡献名称改为 conditional downstream ranking；新增完整闭包/时间窗/部署过滤三范围因子，预测接口显式接受预选边并对缺失指纹 fail-closed。三范围 F1 都是 Rule=.88、LLM=.92，candidate recall=1.0，$C_E$ 的 p=.0759，$C_W/C_I$ 的 p=.0539；不能称统计显著。

残余风险与 5.6-sol 决策：当前合成生成器的 causal_drop=0，$C_W=C_I$，所以仍没有验证 entity-anchor 过滤与 LLM 排名的交互。`r21-sol-sufficiency-20260909T1720` 的 observable-only 断联 fixture 只验证过滤机制会执行，并且事后 candidate recall 为 98/100；它不使用 LLM 分数，也不是数据集级实证。时间迁移门禁显示 hypothetical v2 的 3,258 个 keys 在 legacy cache 中命中 0 个，因此决定为 `NO_GO_WITHOUT_RESCORING`，不得复制旧分数冒充新实验。真正闭环仍需预先声明的自然 entity-disjoint 候选、冻结 prompt/key 后重新评分，并报告逐层 recall 与排名结果。

### Review 1.4：RAG 100% 不可复现

判断：成立，而且代码审计发现问题比评论更严重。检索实际是 keyword Top-1 加 character-bigram cosine fallback；45 个 hard SQL 样本的成功依赖 GT 触发修复。

措施：主表改报无后续 GT 修复的 t=0 通过率 91.0%，hard 70.0%；schema-only 对应为 78.8% overall，压力集为 85.3%。严格审计曾汇总 Full 首轮 63 个 overall-valid 但 SQLite-oracle-false；5.6-sol 复核将其拆分为 45 个 seeded-empty 与 18 个缺表 harness failure，因此该旧汇总不能解释为 63 个语义错误。500/500 只作为被排除的历史值解释，不再是贡献。进一步加入无 GT、无 API 的规则重放边界检查：schema-only 为 350/496（70.6%），Full 为 353/455（77.6%），压力集为 46/64（71.9%）；这不是新生成或独立 benchmark，但明确表明历史 100% 不能解释为无真值 RAG 结果。压力集使用同两类 schema，不构成公开或 schema-disjoint benchmark。

5.6-sol 的 SQLite 复核进一步把 main Full 的 205 个首轮 SQL 行分成 130 个 weak-witness pass、45 个 seeded-empty、18 个因 simple harness 未创建 `bastion_log` 导致的缺表失败，以及 12 个 complex skip；stress Full 的 26 个首轮 SQL 行全部 skip。空结果不自动等于语义错误，缺表是 evaluator failure，skip 没有被评分，故这些字段不能称 denotation accuracy。仓库没有冻结的未见 schema、可执行数据库实例或 expected result sets；本轮决定不在同一数据上消耗 API token 重跑，也不把现有数据重命名为 schema-disjoint。后续必要实验仍是按 schema 隔离训练/开发/测试、冻结测试集后再开发 prompt、生成与修复阶段禁止读取 GT，并分别报告 syntax、execution 和 denotation accuracy。

### Review 1.5：分析员负担没有用户研究

判断：完全成立。边数少不等于调查更快或决定更正确。

措施：删除所有节省分钟数和认知负担结论。保留“平均 140.9 条过滤候选边缩为一条 5 边路径”这一可观测事实，并明确它不是用户效益证据。

后续必要实验：交叉设计用户研究，至少比较 completion time、decision accuracy、confidence calibration、漏报和主观负担；任务顺序随机化并记录分析员经验。

### Review 2：w(e)=-log(1-p(e)) 的方向

判断：审稿人完全正确，不应辩解为无关紧要的排版错误。对于最小路径，p=0.9 的旧权重大于 p=0.1，确实会偏好低语义分数。

措施：实现改为 w(e)=-log(clip(p(e), 1e-5, 1-1e-5))；验证高 p 对应低 cost、路径加和等价于最大化分数乘积、0/1 边界有限、NaN/Inf/越界输入被拒绝。所有主表重新运行，旧 0.96 不再保留。

## 四、工程自验证结果

- 完整测试：53/53 通过（2026-09-09 复核；新增候选范围接口、冻结路径回放、严格 Text-to-SPL 指标、无 GT 重放边界、指纹时间迁移门禁、实体断联机制 fixture、SQLite oracle 范围和文稿绑定测试）。
- 主 canonical run：manifest 和所有 payload SHA-256 通过。
- 候选范围因子 run：`r13-factorial-full-20260909T1300`，完整闭包分数表 2,905/2,905 覆盖，manifest 通过。
- Text-to-SPL 严格审计 run：`r14-strict-audit-20260909T1330`，manifest 通过，重复 run ID 被拒绝且原 manifest 不变；无 GT/无 API 重放 run：`r14-strict-audit-gtfree-20260909T1430`，manifest 通过。
- R1.3/R1.4 机械边界审计 run：`r16-boundary-audit-20260909T1600`，manifest 通过；5.6-sol 高判断 run：`r21-sol-sufficiency-20260909T1720`，manifest SHA-256 `463794CBBD0C9EC43C8F2CC5A3753CB1D47DE4FFA90298F46CD5F83A7D0C378A`，API calls=0。前一个 `r20` 诊断因 C_W 定义漂移保留但已明确 superseded，论文不得引用。
- LaTeX：历史 C009 PDF 为 16 页且通过既有视觉审计；当前 R13/R14 集成源在本机达到 17 页 XDV，但离线 TeX 缓存缺少 `cmmi5.pfb`，尚未产生可替换 PDF，不能把当前源称为已完成最终编译。
- PDF 文本核对：不存在 0.96、未解析 ?? 或 DARPA schema 表。
- 视觉核对：主结果、置换、试点、复现映射、逐 campaign 和 Text-to-SPL 表均在页面边界内。
- 遗留完整性：基线文件中只有两份已批准的 4.4 源代码和主论文源文件发生变化；测试产生的 pycache 已按基线字节恢复。

## 五、目前不能声称的内容

1. 不能声称统计显著，因为 $C_E$ 经验 p=0.0759、$C_I$ 经验 p=0.0539。
2. 不能声称企业 SOC 泛化或真实企业日志验证。
3. 不能声称端到端 provenance graph 构造有效。
4. 不能声称自动 chain start 已解决。
5. 不能声称 100% Text-to-SPL 或跨 schema 可复现。
6. 不能声称减少分析员时间、认知负担或提高决策质量。
7. 不能把轻量控制称为 Captain、WATSON 或 NoDoze 的官方实现。
8. 不能把冻结二元 ranking score 称为校准概率或统计 MLE。

## 六、提交前仍需人工完成

1. 用真实作者姓名、单位、邮箱和 ORCID 替换 Anonymous Author(s)；当前材料不足，不能代填。
2. 按会务第二封邮件核对页数、版权、最终格式和提交入口。
3. 决定是否公开代码/不可变产物；如果公开，给论文补充稳定匿名或最终 URL 和许可证。
4. 核对所有参考文献的最终卷期页码与 DOI；本轮只验证了论文内部证据，没有替作者确认每条书目元数据。
5. 不要在提交前把已经删除的旧 0.96、DARPA、自动起点或 100% RAG 表重新粘回论文。
