# 4.5.2 端到端管线时延（与仓库插桩定义严格对齐）

> 本节正文与表注须与 `4.5/run_452_pipeline_bench.py` 头部「术语映射」及实际 CSV 的 `note` 字段一致；勿使用本文档未实现的「Text-to-SPL / 意图缓存 / ElasticSearch」等叙事。  
> **仓库维护（全文 note）**：`4.5` 下 452 相关 CSV 中凡 `n=1` 的实测行已统一为 `measured;single_shot;…`，不再使用 `measured;p95;n=1`。C_* 完整示例：  
> `measured;single_shot;n=1;rho=3000;cache=fresh_campaign;clear_each_rep=True;dry_run=False;api_http`（与 `results_452_pipeline_p95_ms.csv` 一致；`rho_compare` 中 mock 行为 `dry_run=True;api_mock`）。  
> 生成实验总结 Word：`EXP45_BUILD_ASCII_ONLY=1 python build_45_exp_summary_report_docx.py` → 优先 `exp45_summary_report_build.docx`，若文件被占用则写入 `exp45_summary_report_run.docx`。

## 表 4-5-2 流水线分段墙钟（单次冷启动剖析，$\rho=3000$）

**计量协议**：在 `PIPELINE_452_CLEAR_EACH_REP=1`、磁盘语义缓存各 repetition 截断为空的条件下，对每一战役执行 **$N=1$** 次重复；表中为**单次轨迹的墙钟分解**，**不**报告 P95/分位数（$N=1$ 下无分布意义）。若需 P95，须另行 `PIPELINE_452_N≥10` 并单独表注。

| Scenario | $T_{\mathrm{compile}}$(ms) | $T_{\mathrm{retrieval}}$(ms) | $T_{\mathrm{LLM,prune}}$(ms) | $T_{\mathrm{total}}$(s) | 备注 |
|:---|---:|---:|---:|---:|:---|
| C_01 | 0.12 | 66.61 | 17776.11 | 17.84 | 与 `results_452_pipeline_p95_ms.csv` 一致；`note` 含 `measured;single_shot;n=1`（非 p95） |
| C_05 | 0.11 | 78.48 | 18257.32 | 18.34 | 同上 |
| C_08 | 0.11 | 78.16 | 14967.96 | 15.05 | 同上 |
| Human（示意） | — | — | — | 2700 | 仅对比量级，`illustrative_reference_only` |

**术语（与代码一致）**

- **$T_{\mathrm{compile}}$**：`build_provenance_graph(ρ)` **完成之后**，对单场 GT 做切片并执行 **`captain_backward_edges(G, \mathrm{alert})`**（从告警沿有向边反向搜索可达边集）的墙钟时间；**本地内存图操作**，不包含大模型调用。
- **$T_{\mathrm{retrieval}}$**：**整图** `build_provenance_graph(ρ)` 的墙钟时间（本仓库中为**合成噪声下的出处图生成/装载**路径）；**不是**对生产 SIEM/数据湖的单次 SPL 下发或 ES 索引扫描，除非正文另节给出等同定义与链路。**与 NoDoze 等面向真实告警日志溯源的工作仅可作受控类比，不可等同为「已在生产 SIEM 上复现相同 I/O」**。
- **$T_{\mathrm{LLM,prune}}$**：`engine_llm_trace(..., \mathrm{semantic\_pruning}=\mathrm{true})` 墙钟；含对云端 API 的**同步**分批提示、语义指纹粗估、MLE 路径及路径上细化等；**远端调用与解码主导**。

## 正文段落（可粘贴）

在 4.5.1 从拓扑侧刻画剪枝后状态空间之后，本节从**运行时墙钟**分解 LLM-Trace 管线的开销结构。**计时定义与开源插桩脚本 `run_452_pipeline_bench.py` 完全一致**（见脚本 docstring 中三段映射），以便审稿人与复现者对照。

实验在固定背景噪声 $\rho=3000$、每场 **单次重复（$N=1$）** 且**每 repetition 清空磁盘语义指纹缓存**的条件下，对 C_01 / C_05 / C_08 给出**单次冷启动剖析（single-shot cold-start profiling）**；表 4-5-2 为**单轨迹点估计**，**不**使用 P95 等顺序统计量表述。$T_{\mathrm{compile}}$ 处于亚毫秒量级，对应**告警触发的 Captain 式反向边集枚举在小规模候选图上的本地代价**，而非「意图编译命中查询缓存」或 Text-to-SPL 等未在本节实现中出现的机制。$T_{\mathrm{retrieval}}$ 为**全图** `build_provenance_graph(ρ)` 的生成耗时，属于**受控合成数据**下的图构建环节；与 NoDoze 等工作在真实告警日志上的 I/O 形态**不可直接等同**，仅可在讨论层作**受控类比**。$T_{\mathrm{LLM,prune}}$ 在表中占绝大多比例，符合**同步 HTTP 批请求**访问公网 API 时 RTT 与解码主导的形态；算法层通过**语义指纹等价类归并**将评分单元从边数收缩到指纹类数，从而降低批次数相对朴素逐边调用的增长（参见第 5 章局限中的复杂度说明）。**更高 $\rho$** 下 Captain 候选与指纹类数仍可显著增加，墙钟可升至分钟级；该拓展行为不构成对表 4-5-2 数值的无界推广。若将同一逻辑置于**本地部署推理**且批策略不变，通常可明显缩短 $T_{\mathrm{LLM,prune}}$ 的墙钟，属部署形态差异。表中 **Human 基线**为示意量级，若正文中引用 **SOC 分析师 MTTR**，须另给**独立文献**支撑，而非仅依赖 CSV 示意行。

## 常见失配与禁止表述（自查清单）

| 禁止 / 高风险 | 建议替换 |
|----------------|----------|
| 称 $N=1$ 结果为 **P95** / CSV 写 `p95;n=1` | **single_shot** + 表注「单次冷启动剖析」；`run_452` 已按 $n$ 自动切换 |
| $T_{\mathrm{compile}}$ = 意图编译 / Query Cache / SPL | **GT 切片 + captain_backward_edges** |
| $T_{\mathrm{retrieval}}$ = ES / 数据湖索引扫描 | **build_provenance_graph($\rho$)**（合成图构建） |
| 用 PagedAttention 支撑「HTTP 批提示」 | 改用 **威胁狩猎+LLM** / **本文系统设计** 类引用，或 **不写** |
| 声称「锁定 18 s」适用于任意 $\rho$ | 写明 **$\rho=3000$ 单次冷启动** + 高 $\rho$ 另报或放局限 |
| 2700 s 作工业界铁律 | **示意**或加 **ACM CSur 等** 引用并核对语境 |

---

*文件路径：`4.5/sec_4_5_2_pipeline_latency_aligned_zh.md` — 与 `run_452_pipeline_bench.py` 第 6–11 行（含 `note` 规则）及当前 `results_452_pipeline_p95_ms.csv` 逐格对齐。*
