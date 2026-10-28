# v22 Structural Inventory (zero-deletion EN translation)

- Source: `f:\llm_trace_exp\LLM_Trace_EI_Conference_Paper_v22.docx`
- Paragraphs: **224**
- Images in `word/media`: **5**
- Section headings (merged): **30**
- Figure captions: **4** (numbers present: [1, 3, 4, 5]; note: 图2 caption absent; media=5)
- Table captions (incl. 表A*): **28**
- P1 rename table captions: **5**

## 1. Section headings

- [heuristic|p3|Normal] 摘要
- [style|p6|Heading 1] 1  引言
- [style|p14|Heading 1] 2  相关工作
- [style|p18|Heading 1] 3  方法
- [style|p22|Heading 2] 3.1  威胁模型与问题定义
- [style|p27|Heading 2] 3.2  意图捕获与 RAG 合规注入
- [style|p29|Heading 2] 3.3  Text-to-SPL 编译与执行
- [style|p31|Heading 2] 3.4  出处图构建与 Captain 闭包
- [style|p33|Heading 2] 3.5  时空过滤与 MLE 单路径
- [style|p39|Heading 1] 4  实验设置
- [style|p51|Heading 2] 4.1  LLM 与复现配置
- [style|p56|Heading 2] 4.2  实验口径
- [style|p58|Heading 1] 5  实验结果与分析
- [style|p60|Heading 2] 5.1  检索前端（简述）
- [style|p71|Heading 2] 5.2  端到端对比：假阳性压缩与路径可审阅性
- [style|p82|Heading 2] 5.3  单路径公平对比与条件增益
- [style|p96|Heading 2] 5.4  三级消融与拓扑剪枝
- [style|p105|Heading 2] 5.5  RAG 消融与语义克隆压力测试
- [style|p111|Heading 2] 5.5b  语义分反事实消融
- [style|p115|Heading 2] 5.6  成本与延迟权衡
- [style|p125|Heading 2] 5.7  链首部署谱系
- [style|p136|Heading 2] 5.8  共适应检验
- [style|p148|Heading 2] 5.9  外部效度：DARPA 层次对照
- [style|p153|Heading 2] 5.10  外部效度：同层真采靶场试点（n=3）
- [style|p159|Heading 2] 5.11  本地部署与后端敏感性
- [style|p173|Heading 1] 6  讨论与局限性
- [style|p177|Heading 1] 7  结论
- [style|p179|Heading 1] 附录 A  实验口径与可复现映射
- [style|p190|Heading 1] 附录 B  Text-to-SPL 辅助评测（主文已压缩）
- [style|p192|Heading 1] 参考文献

## 2. Figure captions

- 图1  LLM-Trace 总体架构与四段流水线（意图捕获与 RAG → Text-to-SPL → Captain 闭包 → MLE 单路径剪枝）
- 图3  四系统攻击边 Precision/Recall/F1 对比（对应表2 全闭包对照设定；公平单路径见表3）。
- 图4  三级消融 F1 与 FP 对比（ρ=3000）；FP 为对数坐标（log scale）
- 图5  管线分段延迟 P95（API 冷启动执行，语义缓存命中≈0%）

- NOTE: 图2 has no caption paragraph; body/appendix references 图2 historically. Media count=5 vs caption count=4.

## 3. Table captions

- 表2  全闭包 FP 爆炸对照（ρ=3000，20战役聚合；非公平 F1 对比）
- 表3 在单路径设定下对比三系统（GT 链首，评测上界）。仓内 Captain-SinglePath F1=0.92、FP=8；Captain-SinglePath-Rule F1=0.90、FP=10；LLM-Trace F1=0.96、FP=4。相对同图同粒度的简化单路径基线分别 +4pp / +6pp；该增量不得外推为对官方 Captain 系统的超越，也不可外推至 UEBA 1-hop 部署轨（§5.7）。
- 表4 按 Captain 表现划分子集：S_gain 为 Captain F1<1.0 的四场战役。宏观 +4pp 主要来自 S_gain（ΔF1=+0.40）；其余 16 场 Captain 已为 F1=1.0，LLM 无增量。该增益不可外推至 UEBA 1-hop 部署轨（§5.7）。
- 表3  单路径公平对比（ρ=3000）
- 表4  条件增益边界（GT 链首，ρ=3000）
- 表20  逐战役增益与回归样例（GT 链首复现轨；摘自 results_per_campaign_gain_boundary.csv）
- 表5 先按边集规模展示闭包膨胀：L1/L2 以多边集评测（说明 FP 不可审），L2 启用 I_causal 后平均 |E| 仍与 L1 相同（163；C_08 均为 161），咽喉同窗噪声无法被硬过滤剔除。为堵住「L3 跃迁仅因改成单路径」的协议质疑，补充同构单路径对照：L2-SP=I_causal + hub 惩罚最短路（即表3 Captain-SinglePath，F1=0.92）；L2-SP-const=同 Dijkstra 流程但语义分全常数化（表18 constant，F1=0.90）；L3=非均匀语义分 MLE（表3，F1=0.96）。因此相对 L2-SP 的 +4pp、相对 L2-SP-const 的约 +6–8pp，才是语义打分增量；L1→L3 的 F1 从 0.059 到 0.96 同时包含输出粒度变化，不得单独解读为 LLM 魔法。
- 表5  消融结果（含同构单路径对照 L2-SP / L2-SP-const）
- 表6  压力子集 RAG 消融
- 表18  语义分反事实（ρ=3000，20 战役聚合；离线缓存）
- 表7  精度—成本帕累托（ρ=3000，20 战役）
- 表8  实践成本对照（单战役量级）
- 表3 以 GT 链首 v1（每战役标注的初始失陷节点，oracle）为评测上界；生产须从告警与闭包拓扑推断 v_start（公式见 §3.1）。表9 在 ρ=3000、20 战役上对四设定复跑同一单路径管线：GT 上界（=表3）；T1b 部署（源点集 S 上 depth/hub/弱先验 argmax，推荐轨）；T2 对照（S 中 longest-path）；T1a 下界（UEBA 告警 1-hop 前驱，Recall 上限约 0.2）。
- 表9  链首部署谱系汇总（ρ=3000，20 战役）
- 表10 在 T1b 链首下复现表3 的公平对比。命名上，Inferred 表示链首由 §3.1 公式自动推断，不再使用 GT v1；FullAPI 表示 LLM 侧走完整 engine_llm_trace 流程（含 path refine，DRY_RUN=false），语义分以主实验 cache 为主、未命中时仍可调用 API。表3 的 LLM-Trace 即同管线的 GT 链首版；表11 则为省略 path refine 的简化评分路径，不宜与表10 混读。Captain-SinglePath-Inferred 与 LLM-Trace-Inferred-FullAPI 分别对应表3 两系统，剪枝与打分逻辑不变，仅链首来源不同。
- 表10  T1b 自动推断链首公平对比（合成基准部署轨）
- 表11  词汇表扰动（GT 链首，ρ=3000）
- 表12  链首恢复率盲化检验（ρ=3000，20 战役）
- 表19  T1b 链首恢复率：超深良性链扰动（ρ=3000）
- 表13  DARPA schema 切片
- 表17  同层真采靶场试点（n=3；主列剪枝 e2e；另报无剪枝下界）
- 表14  后端敏感性：精度对照（ρ=3000，20 战役，GT 链首）
- 表15  冷跑时延对照（20 战役总墙钟）
- 表16  抽检战役 F1 对照（ΔF1≤1pp 为部署可接受阈值）
- 表A1  实验口径对照（表→CSV→脚本）
- 表A2  T1b 链首恢复率分战役（ρ=3000；与正文表9 MACRO 20/20 对应）
- 表A3  逐战役攻击边 F1（GT 链首，ρ=3000；聚合 F1=0.96，FN=4）
- 表A4  盲化后 Captain 单路径 F1（T1b 链首；口径不同于表10）

## 4. Counts

| Metric | Count |
|---|---|
| Paragraphs | 224 |
| word/media images | 5 |
| Headings | 30 |
| Figure captions | 4 |
| Table captions | 28 |

### Media files

- `word/media/image1.png`
- `word/media/image2.png`
- `word/media/image3.png`
- `word/media/image4.png`
- `word/media/image5.png`

## 5. Keyword / section presence

| Keyword | In heading | In body | Exists |
|---|---|---|---|
| pilot | False | True | True |
| 真采 | True | True | True |
| 反事实 | True | True | True |
| T1b | False | True | True |

### Matching snippets (up to 8 each)

#### pilot
- p157: 注：F1_LLM/F1_LLM_e2e 为声明性 hub 旁路剪枝后的 e2e；F1_LLM_e2e_unpruned 为同一图上无该剪枝的裸跑下界。p1/p3 无剪枝 F1=0.5，p2=0.0；剪枝后三者均为 1.0。无剪枝仍不低于（且通常远高于）简化 Captain（≈0.006–0.025）。主结论不改用本表替
- p180: 主结论以合成公平单路径为准；表18（语义反事实）、表19（T1b 扰动）、表17（真采有/无剪枝）为防御性证据；Text-to-SPL 细节见附录 B。脚本：scripts/run_counterfactual_semantic.py；scripts/run_t1b_topology_perturb.py；4.6 re

#### 真采
- p1: ——语义反事实、链首扰动与同层真采下界
- p4: 零信任落地后，Tier-2/3 审计常得到过大的出处子图：误报边多、难以审阅。本文关注从咽喉噪声中抽出可解释的攻击边路径（账号/会话粒度，不含自然人映射），提出 LLM-Trace：以 RAG 辅助跨源检索，在反向闭包上对候选边语义打分并用 MLE 提取单路径。主实验在合成应用层基准、公平单路径设定下取得 F1=0.9
- p13: （3）边界贡献：用系统调用对照标出不适用域；用语义分反事实分离 LLM 与单路径约束；用超深良性链量化链首公式脆弱性；用同层真采报告无剪枝下界与剪枝工程设定。
- p24: 防御者能力：具备异构日志采集与集中存储及 UEBA/DLP 告警[25]，但无统一查询语言；分析师可提供自然语言审计意图；生产部署允许声明性会话/代理对齐规则抑制已知旁路（真采试点中单独报告有/无该规则的 e2e，§5.10）。
- p59: 本节按问题陈列证据：（A）闭包是否可审（§5.2）；（B）公平单路径与条件增益（§5.3–5.5）；（C）语义分是否必要——反事实消融（§5.5b）；（D）链首部署与拓扑扰动（§5.7–5.8）；（E）外部边界——系统调用对照、同层真采有/无剪枝、本地模型（§5.9–5.11）。主结论以合成公平单路径为准。
- p153: 5.10  外部效度：同层真采靶场试点（n=3）
- p156: 表17  同层真采靶场试点（n=3；主列剪枝 e2e；另报无剪枝下界）
- p158: 事实：无剪枝 e2e F1∈{0.0,0.5}；剪枝后 F1=1.0；简化 Captain≈0.006–0.025。工程含义：真采咽喉旁路会打断裸跑 e2e，轻量会话/代理对齐规则是可声明的实践组件，而非隐藏的数据作弊。

#### 反事实
- p1: ——语义反事实、链首扰动与同层真采下界
- p4: 零信任落地后，Tier-2/3 审计常得到过大的出处子图：误报边多、难以审阅。本文关注从咽喉噪声中抽出可解释的攻击边路径（账号/会话粒度，不含自然人映射），提出 LLM-Trace：以 RAG 辅助跨源检索，在反向闭包上对候选边语义打分并用 MLE 提取单路径。主实验在合成应用层基准、公平单路径设定下取得 F1=0.9
- p11: （1）机制贡献：在同一候选闭包与单路径输出下，用语义加权压缩咽喉误连；主表公平对比 F1=0.96（+4pp）；离线反事实表明打乱/常数化语义分会使复现轨 F1 从 0.98 降至 0.88/0.90（该复现轨与主表管线不同，不得混读）。
- p13: （3）边界贡献：用系统调用对照标出不适用域；用语义分反事实分离 LLM 与单路径约束；用超深良性链量化链首公式脆弱性；用同层真采报告无剪枝下界与剪枝工程设定。
- p57: 为避免多套 engine 路径与 cache 策略导致数字混读，全文唯一主结论数字为表3 （GT 链首公平单路径 F1=0.96）与表10（T1b 部署轨 F1=0.96）。表4/表18 中的 0.98 仅表示逐战役/离线缓存复现轨，用于增益子集与反事实分析，不得替换主结论。完整映射见附录 A。
- p59: 本节按问题陈列证据：（A）闭包是否可审（§5.2）；（B）公平单路径与条件增益（§5.3–5.5）；（C）语义分是否必要——反事实消融（§5.5b）；（D）链首部署与拓扑扰动（§5.7–5.8）；（E）外部边界——系统调用对照、同层真采有/无剪枝、本地模型（§5.9–5.11）。主结论以合成公平单路径为准。
- p111: 5.5b  语义分反事实消融
- p113: 表18  语义分反事实（ρ=3000，20 战役聚合；离线缓存）

#### T1b
- p26: 链首 v_start 部署谱系（实验对照见 §5.7）：(T1a) UEBA 告警 1-hop——取闭包内 a 的直接前驱；(T1b) 自动推断——在闭包诱导子图源点集 S 上打分 argmax_s[0.5·norm_depth(s)+0.3·norm_hub(s)+0.2·rule_prior(s)]，depth 为
- p57: 为避免多套 engine 路径与 cache 策略导致数字混读，全文唯一主结论数字为表3 （GT 链首公平单路径 F1=0.96）与表10（T1b 部署轨 F1=0.96）。表4/表18 中的 0.98 仅表示逐战役/离线缓存复现轨，用于增益子集与反事实分析，不得替换主结论。完整映射见附录 A。
- p126: 表3 以 GT 链首 v1（每战役标注的初始失陷节点，oracle）为评测上界；生产须从告警与闭包拓扑推断 v_start（公式见 §3.1）。表9 在 ρ=3000、20 战役上对四设定复跑同一单路径管线：GT 上界（=表3）；T1b 部署（源点集 S 上 depth/hub/弱先验 argmax，推荐轨）；T2 对
- p129: T1b 链首 20/20（附录 A2）故 LLM 仍为 0.96；Captain 0.88 系推断管线与表3 的 I_causal 实现差异。T2 链首 0/20，T1a 下 LLM 与 Captain 同为 0.33（链首过近，语义剪枝无效）。
- p130: 注：Captain 来自 results_captain_singlepath*.csv，LLM 来自 results_oracle_*_api.csv；T1b 打分不用 attack 标签，语义分复用 llm_trace_cache.json。
- p131: 表10 在 T1b 链首下复现表3 的公平对比。命名上，Inferred 表示链首由 §3.1 公式自动推断，不再使用 GT v1；FullAPI 表示 LLM 侧走完整 engine_llm_trace 流程（含 path refine，DRY_RUN=false），语义分以主实验 cache 为主、未命中时仍可调用
- p132: 表10  T1b 自动推断链首公平对比（合成基准部署轨）
- p134: T1b 部署轨上，相对同设定仓内简化单路径基线，LLM 由 0.88 升至 0.96（+8pp），与表3 同向；链首 20/20 仅在合成基准成立，真实拓扑待验证（§5.8），且超深良性链可使恢复率降为 0。

## 6. P1 rename candidates in table captions (WATSON/Captain/SIEM)

- hits=['Captain']: 表3 在单路径设定下对比三系统（GT 链首，评测上界）。仓内 Captain-SinglePath F1=0.92、FP=8；Captain-SinglePath-Rule F1=0.90、FP=10；LLM-Trace F1=0.96、FP=4。相对同图同粒度的简化单路径基线分别 +4pp / +6pp；该增量不得外推为对官方 Captain 系统的超越，也不可外推至 UEBA 1-hop 部署轨（§5.7）。
- hits=['Captain']: 表4 按 Captain 表现划分子集：S_gain 为 Captain F1<1.0 的四场战役。宏观 +4pp 主要来自 S_gain（ΔF1=+0.40）；其余 16 场 Captain 已为 F1=1.0，LLM 无增量。该增益不可外推至 UEBA 1-hop 部署轨（§5.7）。
- hits=['Captain']: 表5 先按边集规模展示闭包膨胀：L1/L2 以多边集评测（说明 FP 不可审），L2 启用 I_causal 后平均 |E| 仍与 L1 相同（163；C_08 均为 161），咽喉同窗噪声无法被硬过滤剔除。为堵住「L3 跃迁仅因改成单路径」的协议质疑，补充同构单路径对照：L2-SP=I_causal + hub 惩罚最短路（即表3 Captain-SinglePath，F1=0.92）；L2-SP-const=同 Dijkstra 流程但语义分全常数化（表18 constant，F1=0.90）；L3=非均匀语义分 MLE（表3，F1=0.96）。因此相对 L2-SP 的 +4pp、相对 L2-SP-const 的约 +6–8pp，才是语义打分增量；L1→L3 的 F1 从 0.059 到 0.96 同时包含输出粒度变化，不得单独解读为 LLM 魔法。
- hits=['Captain']: 表10 在 T1b 链首下复现表3 的公平对比。命名上，Inferred 表示链首由 §3.1 公式自动推断，不再使用 GT v1；FullAPI 表示 LLM 侧走完整 engine_llm_trace 流程（含 path refine，DRY_RUN=false），语义分以主实验 cache 为主、未命中时仍可调用 API。表3 的 LLM-Trace 即同管线的 GT 链首版；表11 则为省略 path refine 的简化评分路径，不宜与表10 混读。Captain-SinglePath-Inferred 与 LLM-Trace-Inferred-FullAPI 分别对应表3 两系统，剪枝与打分逻辑不变，仅链首来源不同。
- hits=['Captain']: 表A4  盲化后 Captain 单路径 F1（T1b 链首；口径不同于表10）

### Unique display-name tokens

- `Captain`
- `Captain-SinglePath`
