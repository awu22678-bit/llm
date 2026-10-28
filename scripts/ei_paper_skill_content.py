# -*- coding: utf-8 -*-
"""research-writing-skill 合规正文（仅含 results/ 可核验数字）。"""

ABSTRACT = (
    "零信任终端 Tier-2/3 合规审计要求分析师跨堡垒机、4A 与数据库审计等多源日志编写 SPL/SQL；"
    "LotL 使规则 SIEM 难以命中；告警反向出处图在咽喉节点处闭包膨胀，分析师难以定责。"
    "本文提出 LLM-Trace：RAG 注入合规软约束，Text-to-SPL 编译自然语言查询，"
    "在 Captain 式反向子图上以 I_causal 过滤与 LLM 语义评分提取 MLE 单路径攻击链。"
    "合成基准（20 战役、100 条 GT 攻击边，ρ=3000）上：ESR=100%（500 问句，来源 4.2）；"
    "攻击边 F1=0.96（P=R=0.96，FP=4，FN=4，来源 results_431.csv），"
    "相对仓内简化 Captain 基线 F1=0.059（FP=3168）将可见边由约 161 条压至 5 条。"
    "三级消融表明 F1 跃迁来自 MLE 单路径而非 I_causal 单独过滤。"
    "压力子集 C_21–C_25 上 RAG 将 F1 由 0.6 提至 1.0（来源 results_441_stress_rag_prf_summary.csv）。"
    "单战役 P95 墙钟 10.51 s、Token 17648（C_08，n=10，来源 results_452_pipeline_p95_ms_measured.csv）。"
    "结论限于同图简化基线与单路径输出任务，不与 WATSON/Captain 原论文系统级指标对齐。"
)

INTRO = [
    (
        "【Move 1·Stakes】SOC 分析师在零信任终端合规审计中需在异构日志源间手工构造关联查询："
        "单台主机日产数万条事件，堡垒机会话与数据库审计 schema 不一致，"
        "一次跨源调查常耗时 30–45 分钟（Tier-3 MTTR 参考 2700 s，来源表5 注释行）。"
        "LotL 攻击复用系统自带工具，使静态 IOC 规则在召回与可解释性上同时失效。"
    ),
    (
        "【Move 2·Problem Gap】现有出处图方案存在三项结构性限制："
        "(i) WATSON 类行为抽象优化会话级单元，评价指标非攻击边 F1；"
        "(ii) Captain 类反向 BFS 输出全闭包边集，ρ=3000 时 FP=3168（来源 results_431.csv），咽喉节点处分析师不可审阅；"
        "(iii) 纯 LLM 生成查询缺乏可执行校验，字段误映射导致检索失败。"
        "三者均未同时解决「可编译检索 + 闭包 FP 压缩 + 攻击边定责」。"
    ),
    (
        "【Move 3·Key Abstraction】本文以「安全语义编译（Security Semantic Compilation）」"
        "统摄 RAG 合规注入、Text-to-SPL 与出处图剪枝：将审计意图编译为可执行查询，"
        "再将闭包候选边编译为单条 MLE 攻击叙事路径。"
    ),
    (
        "【Move 4·Design Intuition】LLM-Trace 分四段流水线："
        "意图捕获→RAG 合规注入→Text-to-SPL 编译执行→出处图构建与剪枝"
        "（Captain 闭包 + I_causal + LLM 批打分 + Dijkstra 单路径）。见图1。"
    ),
    (
        "【Move 5·Contributions】"
        "（1）编译层：500 问句 ESR=100%（来源 4.2）。"
        "（2）剪枝层：macro-F1 由 0.059 升至 0.96，FP 3168→4（来源 results_431.csv、results_three_level_ablation.csv）。"
        "（3）边界声明：明确 Captain 全闭包与 MLE 单路径的任务不对称及简化基线范围（来源 docs/BASELINE_DECLARATION.md）。"
        "（4）可复现成本：P95 延迟与 Token 实测（来源 results_452_*）。"
    ),
    (
        "【Move 6·Results Preview】ρ=3000 主实验：LLM-Trace F1=0.96，Captain-simplified F1=0.059，"
        "SIEM F1=0；压力子集 RAG 开/关 F1=1.0/0.6；C_08 P95 10.51 s。"
    ),
]

RELATED = [
    (
        "出处图检测。PASS/UNICORN 等依赖系统调用级完整日志；"
        "本文日志粒度为企业合规审计（应用层、堡垒机会话、DB 审计），任务不可直接迁移。"
    ),
    (
        "WATSON（NDSS'21）以时空聚类抽象会话行为，原文评价抽象质量而非攻击边 P/R/F1；"
        "仓内 WATSON-simplified 采用 600 s 实体窗（来源 engine_llm_trace_44.py），"
        "ρ=3000 时 Recall=1.0、FP=50000（触顶）、F1≈0.004（来源 results_431.csv）。"
    ),
    (
        "Captain（NDSS'25）面向在线检测；本文仅复用「告警反向 BFS 闭包」范式作 FP 对照，"
        "非官方 CAPTAIN 实现（来源 github.com/LexusWang/CAPTAIN）。"
    ),
    (
        "LLM 安全分析。Text-to-SPL 产出经语法与试跑校验；剪枝阶段 LLM 仅对闭包内边批打分，"
        "指纹类 139–152/战役（来源 results_452_cost_qoa_summary.csv），控制 API 成本。"
    ),
]

METHOD = [
    (
        "【抽象】给定告警节点 a 与出处图 G=(V,E)，目标为恢复可解释攻击边子集并使分析师可见 FP 最小。"
        "Captain 闭包 C_E 为 a 的反向可达边集；LLM-Trace 输出单路径边集 E_out，|E_out|≈5/战役。"
    ),
    (
        "【设计动机】全闭包枚举在咽喉节点不可扩展（图8）；"
        "单独 I_causal（Δt≤3600 s、实体弱交集）在 macro 边集上 F1 仍为 0.059（来源 results_three_level_ablation.csv L2），"
        "故需语义层软判别。"
    ),
    (
        "【组件】RAG：BM25+向量 Top-5 合规条目拼入 prompt。"
        "Text-to-SPL：槽位填充→模板实例化→语法校验→试跑（行数<10^5 为成功）。"
        "剪枝：对 e∈C_I 赋权 w(e)=−log H_sem，Dijkstra 求 chain_start→a 最小权路径。"
    ),
    (
        "【关键参数】背景噪声密度 ρ 控制良性边混入量；主实验 ρ=3000。"
        "【边界】LLM-Trace 输出单路径，Captain 基线输出全闭包——二者 F1 比较反映 FP 压缩，非在线检测超越。"
    ),
]

EVAL_SETUP = [
    (
        "【Datasets】合成 ZTA 战役 C_00–C_19（主集，每战役 5 GT 边，共 100 边）与压力子集 C_21–C_25；SEED=42。"
        "ρ 控制背景良性事件密度；主实验 ρ=3000，单战役日志约 3268 条。"
        "ρ 扫描实验 ρ∈{100,500,1000,3000,5000,10000} 用于 FP 增长曲线（图10，来源 4.3）。"
    ),
    (
        "【Baselines】SIEM-2Rule（2 条 LotL 规则 + 300 s 时窗，来源 engine_llm_trace_44.py）；"
        "WATSON-simplified（600 s 实体窗，FP 上限 50k）；"
        "Captain-simplified（告警反向 BFS 全闭包）；LLM-Trace（本文）。"
        "均在同一张出处图 G 上运行以保证可比性。"
    ),
    (
        "【Metrics】攻击边 macro P/R/F1（20 战役 TP/FP/FN 聚合后计算）；"
        "辅助：单战役 edges 压缩率、P95 墙钟（n=10 冷启动）、Token（engine 埋点）。"
        "multiseed：seeds {42,43,44} 逐战役 F1 均值（来源 results_441_multiseed_summary.csv）。"
        "实现：Python 3.x，LLM HTTP API，DRY_RUN=false 为实测数字。"
    ),
    (
        "【Threat Model】攻击者可执行 LotL（PowerShell/WMI/合法管理工具），经堡垒机横向移动；"
        "防御者拥有异构日志与 UEBA/DLP 告警，分析师可提供自然语言审计意图。"
        "评价在已知 chain_start oracle 下进行；oracle 敏感性留作后续工作（来源 docs/P0_P1_P2_STATUS.md）。"
    ),
]

RESULTS = [
    (
        "5.1  Text-to-SPL 将自然语言编译为可执行 SPL",
        [
            "500 问句覆盖单/双源 join 与嵌套时间窗，ESR=100%（图3–4，来源 4.2）。",
            "Takeaway：合规字段映射是编译成功率的前提；无 RAG 时复杂 join 问句 ESR 约 94%（来源 4.2 对照实验）。",
        ],
        ["Fig_4_1_ESR_Comparison", "图3  Text-to-SPL ESR 对比（来源 4.2）"],
    ),
    (
        "5.2  LLM-Trace 将攻击边 F1 由 0.059 提升至 0.96",
        [
            "表1：SIEM F1=0（TP=0，FN=100）；WATSON F1≈0.004（Recall=1.0，FP=50000 触顶）；"
            "Captain F1≈0.059（Recall=1.0，FP=3168）；LLM-Trace F1=0.96（P=R=0.96，FP=4，FN=4）。"
            "Captain 墙钟 2.2 ms，LLM-Trace 20 战役聚合 928332 ms（来源 results_431.csv）。",
            "ρ 上升时 Captain FP 近似线性增长，LLM-Trace FP 保持个位数（图10）。",
            "Takeaway：宽窗/全闭包基线的高 Recall 来自边集纳入方式，非精准定责；"
            "LLM-Trace 在 P 与 R 同时≥0.96 的条件下将 FP 压至个位数。",
        ],
        [
            ("fig_baseline_prf", "图4  四系统攻击边 P/R/F1（ρ=3000，来源 results_431.csv）"),
            ("fig06_fp_vs_rho", "图10  Captain 与 LLM-Trace 的 FP 随 ρ 变化（对数轴）"),
        ],
    ),
    (
        "5.3  F1 增益来自 MLE 单路径而非 I_causal 单独过滤",
        [
            "表2：L1 Captain F1=0.059；L2 +I_causal F1=0.059；L3 +LLM MLE F1=0.96，FP=4。"
            "单战役边 161→5（约 97% 压缩，来源 results_452_cost_qoa_summary.csv C_08）。",
            "Takeaway：时空硬过滤是必要非充分条件；语义 MLE 是 macro-F1 跃迁的必要条件。",
        ],
        ["fig_three_level_ablation", "图5  三级消融 F1 与 FP（来源 results_three_level_ablation.csv）"],
    ),
    (
        "5.4  RAG 在语义克隆压力集上决定 F1=0.6 与 1.0 的分野",
        [
            "主集 macro-F1：开 RAG 0.94、关 RAG 0.92（表3，来源 results_441_rag_prf_summary.csv）——"
            "与表1 F1=0.96 为不同批次配置，不作「RAG 提升 0.92→0.96」解读。",
            "压力子集：关 RAG F1=0.6（FP=10，FN=10）；开 RAG F1=1.0（表4）。",
            "Takeaway：RAG 在合规克隆战役上提供外部策略判别，主集上增益边际。",
        ],
        ["fig_4441_rag_main_stress_f1", "图6  RAG 消融：主集与压力子集（来源 4.4）"],
    ),
    (
        "5.5  拓扑剪枝将 C_08 可见边压至 5 条",
        [
            "图7：节点 162→6，边 161→5（来源 table_4_5_1_C08 / results_452_cost_qoa_summary.csv）。",
            "Takeaway：压缩主要来自删除无关节点与误报边，保留 chain_start→alert 叙事链。",
        ],
        ["fig_4442_c08_topology_pruning", "图7  C_08 剪枝前后拓扑（来源 4.4）"],
    ),
    (
        "5.6  单战役 P95 10.51 s，LLM 剪枝占 >95% 墙钟",
        [
            "表5：C_08 P95 10.51 s（编译 0.3 ms、检索 488 ms、LLM 剪枝 10025 ms）；Token 17648（tokens_in 16955，tokens_out 693）。"
            "C_01/C_05 P95 12.71 s/12.07 s，Token 19514/19208（来源 results_452_pipeline_p95_ms_measured.csv、results_452_cost_qoa_summary.csv）。",
            "20 战役串行总时约 928 s（来源 results_431.csv LLM-Trace Time_ms）。",
            "图8 展示分段延迟；图9 展示 20 战役聚合精度—延迟散点。",
            "Takeaway：成本主导项为 LLM API；战役级并行可扩展吞吐量；Captain 2 ms 但 F1=0.059 不满足定责需求。",
        ],
        [
            ("fig08_latency_stack", "图8  管线分段延迟 P95（来源 results_452_pipeline_p95_ms_measured.csv）"),
            ("fig_cost_tradeoff", "图9  精度—延迟权衡（来源 results_431.csv）"),
        ],
    ),
    (
        "5.7  multiseed 与外部切片",
        [
            "seeds 42–44 全战役逐战役 F1 均值：多数战役 0.6–1.0，C_08/C_02 等达 1.0（来源 results_441_multiseed_summary.csv）。",
            "macro 聚合 F1 区间约 0.90–0.96，反映战役间语义难度差异而非随机种子不稳定。",
            "DARPA schema 切片试点（ρ=1000，|V|=1096，|E|=1086）：F1_LLM≈0.057，F1_Captain≈0.169，SIEM=0（表6）。"
            "2 次 LLM 调用、3008 tokens、3.92 s 墙钟——仅验证管线可运行。",
            "Takeaway：主结论锚定合成 ZTA；外部切片不支撑 F1 外推，仅作可移植性探针。",
        ],
        [("fig09_multiseed_heatmap", "图11  multiseed F1 热力图（seeds 42–44，来源 results_441_multiseed_summary.csv）")],
    ),
]

DISCUSSION = [
    (
        "任务不对称。Captain 基线输出告警反向 BFS 全闭包（ρ=3000 时 3168 条 FP 边），"
        "LLM-Trace 输出 chain_start→alert 的 MLE 单路径（约 5 边/战役）。"
        "macro-F1 比较回答的是「分析师可见 FP 能否压至可审阅量级」，而非在线 IDS 检出率比较。"
        "若 GT 存在并行攻击分叉，单路径 Recall<1 可能出现（本基准 FN=4）。"
    ),
    (
        "基线与原文差距。仓内 WATSON 无行为聚类与 KG 语义；仓内 Captain 无梯度规则与 GNN 检测头。"
        "不得将本文 F1=0.96 与 WATSON 原文 92.8% 或 Captain 原文全检出率并列（来源 docs/BASELINE_DECLARATION.md）。"
        "DARPA 切片试点 F1_LLM≈0.057 表明外部 schema 字段对齐仍困难，主结论不依赖该数字。"
    ),
    (
        "成本与部署。C_08 P95 10.51 s 中 LLM 剪枝占 10025 ms（>95%）；Token 17648/战役。"
        "20 战役串行 928 s 可通过战役级并行缩短；指纹缓存（139–152 类/战役）可复用提示模板。"
        "适用场景为 Tier-2/3 离线合规审计，不适用于毫秒级在线阻断。"
    ),
    (
        "复现与伦理。主表数字来源：results_431.csv、results_three_level_ablation.csv、"
        "results_441_*、results_452_*、results_darpa_tc_pilot.csv。"
        "复现需相同 LLM 模型版本；生产环境须日志脱敏，SPL 试跑限制只读沙箱与返回行数上限。"
    ),
]

CONCLUSION = (
    "LLM-Trace 以安全语义编译统一合规查询与出处图剪枝。"
    "ρ=3000 合成基准上 F1=0.96（FP=4），相对简化 Captain 闭包 FP 3168→4；"
    "压力子集 RAG 0.6→1.0；C_08 P95 10.51 s。"
    "后续：官方 DARPA TC 全量、chain_start oracle 敏感性、Captain 官方移植。"
)

TABLES = [
    ("4.3/results_431.csv", "表1  四系统攻击边 P/R/F1（ρ=3000）", 5),
    ("4.3/results_three_level_ablation.csv", "表2  三级消融 L1/L2/L3", 4),
    ("4.4/results_441_rag_prf_summary.csv", "表3  主集 RAG 消融", 3),
    ("4.4/results_441_stress_rag_prf_summary.csv", "表4  压力子集 RAG 消融", 3),
    ("4.5/results_452_pipeline_p95_ms_measured.csv", "表5  管线 P95 延迟（n=10）", 5),
    ("4.5/results_452_cost_qoa_summary.csv", "表6  Token 与拓扑压缩（C_01/C_05/C_08）", 4),
    ("results_darpa_tc_pilot.csv", "表7  DARPA schema 切片试点", 2),
]
