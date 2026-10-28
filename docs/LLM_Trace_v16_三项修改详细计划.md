# LLM-Trace v16 三项修改详细计划

**基线文稿：** `LLM_Trace_EI_Conference_Paper_v15.docx`  
**目标投稿：** ISPEC 2026（Practice and Experience）  
**撰写视角：** 15 年审稿经验 + 零信任 / 合规审计 / Text-to-SPL / 出处图 / LLM 工程落地  
**预期收益：** 7.5 → 8.0～8.25（链首推断成功时可达 8.25～8.5）  
**总工期：** 2～3 人日（不含英文稿）

---

## 0. 总原则（三项共用约束）

| 约束 ID | 内容 | 违反后果 |
|---------|------|----------|
| C0-1 | **不得使用 GT `chain_start`（v1）参与任何「自动推断」打分的特征** | 审稿人认定为 Oracle 泄漏，直接拒稿 |
| C0-2 | **所有溯源 F1 对比必须在同一 `G`、同一 `I_causal`、同一单路径输出设定下** | 数字不可比 |
| C0-3 | **每个新表必须注明 CSV 路径与脚本名**（`results_*.csv` + `scripts/run_*.py`） | 可复现性质疑 |
| C0-4 | **摘要/结论不得出现「碾压」「显著优于」「SOTA」；0.96 仅允许标注为「GT 上界」** | 过度宣称 |
| C0-5 | **新实验默认 `SEED=42`、`ρ=3000`、`SMOKE_TEST=false`**，与表2 一致 | 配置漂移 |
| C0-6 | **LLM 语义分复用 `4.3/llm_trace_cache.json`，不重新调 API**（除非 cache miss 且用户授权） | 成本与可比性 |

**完成定义（DoD）：** 生成 `v16.docx` + 全部 CSV 可 `python scripts/...` 一键复现 + 审稿人可在 5 分钟内定位「表→文件→脚本」映射。

---

## 一、修改项 A：链首自动推断（T1+：UEBA 告警 → 源点评分 → MLE）

### A.1 动机（审稿人视角）

表7c 证明：**朴素 UEBA 1-hop 将链首锚定在末跳前驱（v5）时，Recall 上限被路径长度锁死（F1=0.33），LLM 与 Captain 无差别。**  
本项目标不是抬高 GT 上界 0.96，而是回答：

> 「SOC 仅拿到 UEBA 告警节点时，能否用**可部署的图启发式**自动恢复可用链首，使 F1 从 0.33 回升至接近 T2 longest-path（0.78）？」

若成功，贡献从「LLM 增益」转为「**告警→链首→定责 三级部署闭环**」——更符合 ISPEC。

### A.2 链首部署谱系（修改后统一命名）

| 级别 | 名称 | 链首规则 | 论文定位 |
|------|------|----------|----------|
| T0 | GT 上界 | `attack_chain[0]` | 评测上界，非部署假设 |
| T1a | UEBA 1-hop 朴素 | `alert` 的直接前驱 | **下界**：末跳定责 |
| T1b | **链首自动推断（新增）** | 闭包内源点评分 argmax | **本文新增默认部署项** |
| T2 | longest-path 启发式 | 入度 0 源点中到 alert 最远者 | 对照项（T1b 应接近或等于） |
| T3 | 分析师手工指定 | 人工 v1 | 上界补充，可不展开实验 |

**约束 A2-1：** T1b 的打分特征只能来自 `(G, captain_edges, alert)`，禁止读 `attack_edge_set` / `is_attack`（评测时可事后算 F1，推断时不可用）。

### A.3 源点评分函数（待与用户确认后冻结）

**候选源点集合 `S`：** 在 `captain_edges` 诱导子图中 `in_degree==0` 的节点；若为空则退化为子图全部节点。

对每个 `s ∈ S`，定义：

```
score(s) = α · norm_depth(s) + β · norm_hub_penalty(s) + γ · rule_prior(s)
```

| 特征 | 计算方式 | 直觉 |
|------|----------|------|
| `norm_depth(s)` | `shortest_path_length(s, alert)` 在 `S` 上 min-max 归一化 | 偏好远离告警的源点（接近 T2） |
| `norm_hub_penalty(s)` | `1 - norm(in_degree(s))` 或 `1/(1+in_degree)` | 惩罚咽喉 hub 作链首 |
| `rule_prior(s)` | 若 `action(s) ∈ {ssh_login, proxy_connect, ...}` 则 1，否则 0；**仅用节点 action 字段** | 弱 LotL 先验，非 Captain-Rule 全图加权 |

**约束 A3-1：** `α+β+γ=1`；初值建议 `α=0.5, β=0.3, γ=0.2`（需在开发集上调，见 A.6）。  
**约束 A3-2：** 平分时：`(-depth, hub_penalty, -timestamp)` 字典序打破平局（与现有 `ueba_1hop_start` 风格一致）。  
**约束 A3-3：** 权重调参**不得使用 GT F1 作网格搜索目标**；仅允许用无标签代理（如 depth 分布、源点与 GT 一致率）——**见下方「需与用户确认」#1**。

### A.4 实施步骤（逐步执行）

#### Step A4-1：扩展 `scripts/oracle_chain_start.py`

- [ ] 新增 `infer_chain_start(G, captain_edges, alert, *, alpha, beta, gamma) -> str | None`
- [ ] 保留现有 `heuristic_longest_path_start`、`ueba_1hop_start` 不改动
- [ ] 单元自检：对 C_08 打印 `S`、各 `score(s)`、选中源点 vs GT v1（**仅 debug 输出，不进论文**）

**产出：** `scripts/oracle_chain_start.py`（含 docstring 说明禁止 GT 特征）

#### Step A4-2：新建 Captain 基线脚本

- [ ] `scripts/run_captain_singlepath_inferred_start.py`
  - 链首 = `infer_chain_start(...)`
  - 路径 = hub 惩罚最短路（与 `run_captain_singlepath_heuristic.py` 相同）
  - 输出：`4.3/results_captain_singlepath_inferred.csv`

#### Step A4-3：新建 LLM Full API 脚本

- [ ] `scripts/run_oracle_inferred_api.py`
  - 链首 = `infer_chain_start(...)`
  - 管线 = `engine_llm_trace(..., chain_start_override=...)`
  - 输出：`4.3/results_oracle_inferred_api.csv`

#### Step A4-4：运行主实验

```bash
cd f:\llm_trace_exp
python scripts/run_captain_singlepath_inferred_start.py
python scripts/run_oracle_inferred_api.py
```

**约束 A4-4：** 两次运行使用相同 `(alpha,beta,gamma)`；记录于 CSV `Note` 字段。

#### Step A4-5：源点选择准确率（辅助表，不进主 F1 表）

- [ ] `scripts/eval_chain_start_accuracy.py`
  - 列：`Campaign, GT_start, T1a_start, T1b_start, T2_start, match_T1b, match_T2`
  - 输出：`4.3/results_chain_start_accuracy.csv`

**用途：** 解释 F1 回升机制（是「猜对 v1」还是「猜对等价源点」）。

#### Step A4-6：权重敏感性（可选，半天）

- [ ] 固定 `(α,β,γ)` 三档：`(0.5,0.3,0.2)`、`(0.7,0.2,0.1)`、`(0.4,0.4,0.2)`
- [ ] 仅报告 macro-F1 区间，不作 GT 网格搜索
- [ ] 输出：`4.3/results_inferred_weight_sensitivity.csv`

**约束 A4-6：** 若三档 F1 极差 <0.03，正文写「对权重不敏感」；否则需收敛到单档并说明选择理由。

#### Step A4-7：论文表7 扩展

新增 **表7d**（名称可调整）：

| System | 链首级别 | LLM | F1 | FP | FN |
|--------|----------|-----|-----|-----|-----|
| Captain-SinglePath-UEBA-1hop | T1a | 否 | 0.33 | … | … |
| Captain-SinglePath-Inferred | T1b | 否 | ? | ? | ? |
| LLM-Trace-Inferred-FullAPI | T1b | 是 | ? | ? | ? |
| LLM-Trace-Heuristic-FullAPI | T2 | 是 | 0.78 | … | … |

**约束 A4-7：**  
- 若 T1b F1 ≥ 0.70：正文写「T1b 将 UEBA-only 场景从 0.33 恢复至可部署水平」。  
- 若 T1b F1 ≈ T2（0.74～0.78）：写「自动推断与 longest-path 等价，可合并为默认策略」。  
- 若 T1b F1 < 0.50：**不得硬写成功**；改叙事为「链首推断仍开放问题」，保留 0.33 为诚实下界。

#### Step A4-8：方法节 §3.1 增补

- [ ] 在链首三级列表中插入 **T1b 自动推断** 公式与特征表
- [ ] 明确：**T1a 模拟错误工单（锚定末跳）；T1b 为推荐部署默认项**

### A.5 验收标准

| 指标 | 通过线 | 优秀线 |
|------|--------|--------|
| T1b LLM F1 vs T1a | > 0.45 | ≥ 0.70 |
| T1b LLM vs T1b Captain | LLM ≥ Captain +2pp | +4pp |
| T1b vs T2 | \|ΔF1\| ≤ 0.05 | — |
| 源点 match GT | — | ≥ 60% 战役 |

### A.6 需与用户确认（修改项 A）

1. **权重调参伦理：** 是否接受用「与 GT 源点一致率」作调参目标？（不用 F1 仍可能被视为弱监督泄漏）  
2. **`rule_prior` 动作表：** 是否与 `Captain-SinglePath-Rule` 共用同一 `ATTACK_LIKELY` 集合？（共用则需在论文中声明「弱先验，非全图 Rule 基线」）  
3. **T1b 与 T2 若高度重合：** 是否合并为一条部署建议，避免表7 过宽？  
4. **是否允许对 T1b 单独重跑 API cache miss？**（默认禁止，见 C0-6）

---

## 二、修改项 B：叙事统一（摘要/结论双轨 F1，0.96 作上界）

### B.1 动机

v15 摘要已双轨，但**引言贡献(2)、表2 导语、结论**仍可能让读者记住「F1=0.96」单数字。审稿人 15 秒规则：摘要 + 结论 + 表2 第一张表。

### B.2 叙事模板（冻结后全文统一）

**主叙事句（必须出现 ≥2 次）：**

> 「在**可获取初始失陷线索**时（GT 上界或 T2/T1b 启发式链首），LLM-Trace 在咽喉语义克隆处提供约 **+4pp** 可复现增益；**仅 UEBA 末跳告警**时系统退化为 F1≈0.33，LLM 不替代链首定位。」

**数字呈现顺序（强制）：**

1. 部署轨：T1a / T1b / T2 的 F1  
2. 上界轨：GT 下 0.92→0.96  
3. 禁止把 0.96 放在第一句

### B.3 分节修改清单

| 位置 | 操作 | 约束 |
|------|------|------|
| **摘要 第二段** | 保留双轨；GT 0.96 改为「GT 上界」；删任何单独强调 0.96 的从句 | 字数 ≤ 当前 +10% |
| **贡献 (2)** | 改为「GT 上界 0.92→0.96；T2/T1b 轨 0.74→0.78；T1a 双方 0.33」 | 与表7 一致 |
| **§5.3 首段** | 首句先写「GT 上界对比」；+4pp 后接「见 §5.10 条件增益」 | 不删表2 |
| **表2 标题** | 加注「GT chain_start，评测上界」 | — |
| **§6 LLM 增益幅度** | 首句改为条件句：「在 GT 上界设定下…」 | — |
| **结论** | 删「词汇表扰动 0.94」或降至半句；**先写部署轨，再写 GT 上界** | 与摘要对称 |

### B.4 禁用 / 推荐用词

| 禁用 | 替换为 |
|------|--------|
| 「显著提升」「大幅优于」 | 「可复现的 +4pp」「在咽喉子集上」 |
| 「达到 0.96」作主语 | 「GT 上界下达 0.96」 |
| 「击败最强基线」 | 「相对 Captain-SinglePath 提升约 4 个百分点（GT 设定）」 |
| 「端到端优于」 | 「单路径公平对比下」 |

### B.5 实施步骤

- [ ] **Step B5-1：** 用 `grep` 全文检索 `0\.96|显著|优于|击败` in `build_ei_v16.py`  
- [ ] **Step B5-2：** 按 B.3 逐段改写  
- [ ] **Step B5-3：** 摘要与结论**互相对照**，数字集合完全一致  
- [ ] **Step B5-4：** 请第二人（或非作者）做 30 秒测试：「LLM 核心价值是什么？」答案须含「链首 + 咽喉语义」

### B.6 验收标准

- [ ] 摘要不含未标注的 0.96  
- [ ] 结论第一句为部署轨，非 GT  
- [ ] 全文「GT 上界」与「部署轨」术语一致（§3.1 谱系表为准）

### B.7 需与用户确认（修改项 B）

5. **结论是否保留「词汇表扰动 0.94」半句？**（v15 摘要去掉了，结论还保留）  
6. **标题是否维持现名？** 若强调部署，可副标题加「链首谱系与条件语义增益」

---

## 三、修改项 C：「增益边界」节（咽喉/克隆子集条件增益）

### C.1 动机

+4pp 是 **macro 平均**；审稿人会问：「是否 16 个战役 F1=1.0 拉高均值，真实增益只在少数咽喉战役？」  
本节用**分战役 / 分子集**证明：LLM 增益**有条件**——在咽喉语义克隆处，而非全图均匀。

### C.2 子集定义（必须先冻结再跑数）

| 子集 ID | 定义 | 预期战役 | 用途 |
|---------|------|----------|------|
| **S_hub** | 闭包经 `I_causal` 后候选边 ≥100 的战役 | 预计含 C_08 等 | 咽喉压力 |
| **S_clone** | 压力子集 C_21–C_25 | 5 战役 | RAG/克隆 |
| **S_gain** | GT 下 Captain-SinglePath F1 < 1.0 的战役 | C_00,C_01,C_03,C_09（待脚本确认） | 增益载体 |
| **S_easy** | 其余 F1=1.0 战役 | 多数 | 说明增益饱和 |

**约束 C2-1：** 子集划分**仅依 Captain-SinglePath + GT 链首**，不依赖 LLM 结果（避免循环）。  
**约束 C2-2：** `S_gain` 若为空或仅 4 战役，正文写「增益集中在 4/20 战役」，不得写「普遍提升」。

### C.3 实验步骤

#### Step C3-1：分战役双系统对比脚本

- [ ] `scripts/export_per_campaign_gain_boundary.py`
  - 输入：`results_431.csv` 逻辑或逐战役重放（推荐逐战役导出）
  - 对每战役输出：Captain-SinglePath P/R/F1、LLM-Trace P/R/F1、ΔF1、是否在 S_hub/S_gain
  - 输出：`4.3/results_per_campaign_gain_boundary.csv`

#### Step C3-2：子集 macro 聚合

- [ ] 同脚本或 `scripts/aggregate_gain_subsets.py`
  - 输出：`4.3/results_gain_subset_summary.csv`

示例表 **表11 增益边界（GT 链首）**：

| 子集 | 战役数 | Captain F1 | LLM F1 | ΔF1 | 说明 |
|------|--------|------------|--------|-----|------|
| 全集 | 20 | 0.92 | 0.96 | +0.04 | 表2 一致 |
| S_gain | 4 | ? | ? | ? | FN/FP 主要来源 |
| S_hub | ? | ? | ? | ? | 咽喉压力 |
| C_08 单例 | 1 | ? | 1.0 | ? | 定性+定量 |

#### Step C3-3：咽喉边级分析（C_08，可选半天）

- [ ] 导出 C_08 上 Captain 误选边 vs LLM 保留边列表  
- [ ] 输出：`4.3/results_c08_edge_decisions.csv`  
- [ ] 与 §5.3 定性段交叉引用（`concurrent_session` 克隆边）

#### Step C3-4：新增 §5.10「增益边界与条件增益」

建议结构（约 0.5 页）：

1. **动机段：** macro +4pp 掩盖战役间异质性  
2. **表11：** 子集 macro  
3. **机制段：** S_gain 上 LLM 主要在 hub 处改边；S_easy 上饱和  
4. **边界句：** 「不应将 GT 上界 +4pp 外推至 T2/T1b 轨或 UEBA T1a」

**约束 C3-4：** 本节**不得**重复表2 全表；只报告子集与机制。  
**约束 C3-4：** 必须报告 **S_gain 上 ΔF1**；若 ΔF1 < 0.10，写「有限但可定位」。

### C.4 与 RAG 压力子集的关系

- 表4（C_21–C_25 RAG）保留在 §5.5  
- §5.10 仅**引用**「克隆语义见表4」，不合并为一张大表（避免混淆链首与 RAG 变量）

### C.5 验收标准

| 检查项 | 要求 |
|--------|------|
| S_gain 上 ΔF1 | 有具体数字，≥ +0.10 或在 C_08 有边级证据 |
| 全集 ΔF1 | 与表2 一致（0.04） |
| 叙事 | 出现「条件增益」「咽喉子集」；无「全面提升」 |

### C.6 需与用户确认（修改项 C）

7. **S_hub 阈值 100 边是否合适？** 或用 `generate_dataset` 中 `HUB_LOCAL_IDS (v2,v3,v4)` 作结构定义？  
8. **是否接受新增 §5.10（篇幅 +0.5 页）？** 或并入 §6 讨论？（ISPEC 页限）  
9. **C_08 边级表放正文还是附录？**（正文 1 个小表更可审稿）

---

## 四、执行顺序与工期

```
Day 1 上午：A4-1～A4-4（链首推断代码+主跑）→ 看 T1b F1 决定叙事
Day 1 下午：C3-1～C3-2（增益边界 CSV）+ A4-5 源点准确率
Day 2 上午：B5 全文叙事统一 + A4-7/C3-4 写入 build_ei_v16.py
Day 2 下午：通读 + grep 验收 + 生成 v16.docx
```

**门控规则：** 若 Step A4-4 显示 T1b F1 < 0.50，**暂停 A 的正面叙事**，改为「推断失败分析」；B、C 仍执行。

---

## 五、v16 交付物清单

| 类型 | 路径 |
|------|------|
| 论文 | `LLM_Trace_EI_Conference_Paper_v16.docx` |
| 构建脚本 | `scripts/build_ei_v16.py` |
| 链首推断 | `scripts/oracle_chain_start.py`（扩展） |
| | `scripts/run_captain_singlepath_inferred_start.py` |
| | `scripts/run_oracle_inferred_api.py` |
| | `4.3/results_captain_singlepath_inferred.csv` |
| | `4.3/results_oracle_inferred_api.csv` |
| | `4.3/results_chain_start_accuracy.csv` |
| 增益边界 | `scripts/export_per_campaign_gain_boundary.py` |
| | `4.3/results_per_campaign_gain_boundary.csv` |
| | `4.3/results_gain_subset_summary.csv` |

---

## 六、需与用户对齐的问题汇总（请先回复再开干）

| # | 问题 | 选项建议 |
|---|------|----------|
| 1 | T1b 权重调参是否允许用「与 GT 源点一致率」？ | A 固定权重不调 / B 一致率调参 / C 纯人工指定 |
| 2 | `rule_prior` 是否与 Captain-Rule 共用 `ATTACK_LIKELY`？ | A 共用 / B 更小集合 / C 不用 rule 仅 depth+hub |
| 3 | T1b≈T2 时是否合并表格行？ | A 合并 / B 保留两行作验证 |
| 4 | T1b 是否允许新 API 调用？ | A 禁止，仅 cache / B 允许 |
| 5 | 结论是否保留词汇扰动 0.94？ | A 删 / B 保留半句 |
| 6 | 论文标题是否调整？ | A 不变 / B 加副标题 |
| 7 | S_hub 定义用边数阈值还是 v2/v3/v4 结构？ | A 阈值100 / B 结构 / C 两者交集 |
| 8 | §5.10 独立节还是并入 §6？ | A 独立 / B 并入 |
| 9 | C_08 边级表放正文还是附录？ | A 正文 / B 附录 |

---

## 七、评分预期（三项全部完成且 T1b 达标）

| 场景 | 预估评分 |
|------|----------|
| T1b F1 ≥ 0.70 + 表11 清晰 + 叙事统一 | **8.0～8.25** |
| T1b F1 ≥ 0.78 且与 T2 一致 + C_08 边级证据 | **8.25～8.5** |
| T1b F1 < 0.50（诚实报告）+ B/C 完成 | **7.75～8.0**（不降级） |

---

*文档版本：v1.0 | 对应论文 v15 | 待用户回复第六节 9 项后进入实施*
