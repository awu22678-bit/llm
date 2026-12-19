# LLM-Trace: ISPEC 2026 Camera-Ready

> **English below / 英文在下方**

## 论文 / Publication

**LLM-Trace: Single-Path Semantic Attribution on Application-Layer Provenance Graphs for Zero-Trust Tier-2/3 Compliance Auditing**

- **作者 / Authors**　**Anda Wu（武安达，第一作者 / first author）**、Yonggang Gong（龚永罡，通信作者 / corresponding author）
- **出版信息 / Venue**　*Information Security Practice and Experience (ISPEC 2026)*, Springer, Lecture Notes in Computer Science **17296**, pp. **365–383**（论文集书目年份 2027）
- **DOI**　[`10.1007/978-981-92-7531-1_19`](https://doi.org/10.1007/978-981-92-7531-1_19)

[论文书目 / DBLP](https://dblp.dagstuhl.de/db/conf/ispec/ispec2026.html#WuG26) · [会议论文集 / Springer proceedings](https://link.springer.com/book/10.1007/978-981-92-7531-1)

---

## 项目概述

LLM-Trace 是一个针对零信任 SOC 调查场景的语义归因协议。当安全分析师遇到大量候选攻击路径时，该系统使用冻结的大语言模型（LLM）判断来改善单路径排序效果。

**核心问题**：给定一个预先构建的事件依赖图、一个固定告警和一个明确的链起点，冻结的 LLM 判断能否在确定性拓扑控制的基础上改善路径选择？

**核心结果**（已修正）：
- 20 个合成攻击 Campaign，冻结二元 LLM 判断的 Micro-F1 = **0.92**
- 三个确定性单路径控制方法的 Micro-F1 = **0.88**
- 增益 = +0.04，包含 2 次 Campaign 胜利和 18 次持平
- 1,000 次 Campaign 内分数置换：经验 p = 0.054（未达统计显著阈值 α=0.05）
- 这是条件性、基准局部的估计，不代表统计显著、企业 SOC 泛化或分析员负担降低

---

## 目录结构

```
llm_trace_exp/
├── llncs_submit/
│   ├── main.tex              # ISPEC 2026 论文 LaTeX 源（C030 正式提交版）
│   ├── figures/image1.pdf    # Figure 1 矢量正式图
│   ├── figures/image1.png    # Figure 1 300-DPI 预览
│   ├── FULL_paper_no_TODO.tex
│   ├── paper_v35_lncs.tex    # 历史版本
│   └── paper_v36_lncs.tex    # 历史版本
├── camera_ready/             # 审稿修改与审计文档
│   ├── RESPONSE_TO_REVIEWERS_DRAFT.md  # 英文逐条回复
│   ├── REVIEW_CLOSURE_AUDIT_ZH.md      # 逐条闭环审计（中文）
│   ├── R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md  # R1.3/R1.4 现实检查
│   ├── REVISION_ANALYSIS_ZH.md         # 论文整体修订分析
│   ├── tests/                           # 55 个回归测试
│   └── artifacts/                        # 不可变实验产物
├── codex修改和思考/               # 完整修订账本与审计
│   ├── README.md                       # 本目录说明
│   ├── 00_总览与决策/              # 核心判断文档
│   ├── 01_审稿回复/                 # 回复草稿
│   ├── 02_代码和文稿修改diff/      # 历史 diff
│   ├── 03_实验与工程证据/           # 不可变产物
│   ├── 04_历史变更manifest/         # SHA-256 manifest
│   ├── 05_当前论文快照/             # main.tex 快照
│   └── 06_完整修订账本/REVISION_LEDGER.md  # 完整时间线
├── 4.3/                     # 主实验引擎与缓存（冻结）
├── 4.4/                     # 主实验引擎（冻结）
└── 4.6 reality data/        # Pilot 采集数据与脚本
```

---

## 审稿意见闭环状态

| 审稿意见 | 内容 | 状态 |
|---|---|---|
| R1.1 | 缺少真实企业日志 | 部分回应（无独立企业数据） |
| R1.2 | 真实试验完整崩溃 | 部分回应（保留崩溃案例） |
| **R1.3** | **LLM 贡献未与上游过滤解耦** | **部分实证解决（时间窗已测，实体过滤交互待验证）** |
| **R1.4** | **Text-to-SPL 100% 不可复现** | **错误已纠正，外部实证未闭环** |
| R1.5 | 分析员负担未经验证 | 主张已撤回 |
| **R2** | **路径代价方向错误** | **完全解决** |

**当前禁止声称的内容**：
- 统计显著（p = 0.054 > 0.05 阈值，未达到显著性要求）
- 企业 SOC 泛化
- 端到端图构建有效性
- 100% Text-to-SPL 或跨 schema 可复现
- 减少分析员时间或认知负担

---

## 如何复现主实验

### 1. 环境准备

```bash
# Python 3.8+ 依赖
pip install pandas numpy scipy

# 不需要 GPU，不需要 API 调用（分数已冻结）
```

### 2. 运行测试套件

```bash
# 验证所有修改未破坏回归
python -m pytest camera_ready/tests/ -v

# 期望：55 passed, 16 subtests passed
```

### 3. 查看主实验结果

```bash
# 不可变运行目录
# canonical run: synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000
# R13 factorial: r13-factorial-full-20260909T1300
# R14 strict audit: r14-strict-audit-20260909T1330

# 冻结分数表（LLM 判断）
cat 4.3/llm_trace_cache.json | head -c 2000
```

### 4. 构建 PDF

需要安装 Tectonic 或 TeX Live：

```bash
# 使用 Tectonic（推荐）
tectonic llncs_submit/main.tex --outdir llncs_submit/

# 或使用 TeX Live
pdflatex llncs_submit/main.tex
```

---

## 关键不可变产物

| 产物 | SHA-256 | 说明 |
|---|---|---|
| `llncs_submit/main.tex` | `d39d11ab...` | C030 非匿名 Camera-ready 源；六项审稿问题采用读者自洽表述 |
| `llncs_submit/figures/image1.pdf` | `8a73daa3...` | C029 Figure 1 矢量正式图；4.80 x 2.34 in；字体嵌入 |
| `llncs_submit/figures/image1.png` | `f61fd00c...` | C029 Figure 1 的 300-DPI 预览 |
| `ISPEC2026_LLM_Trace_Camera_Ready.pdf` | `26954026...` | C030 Tectonic 0.17.0 最终 PDF，18 页 |
| `ISPEC2026_LLM_Trace_LaTeX_Submission.zip` | `1b392a8d...` | C030 最小提交包；仅含 `main.tex`、`llncs.cls`、`figures/image1.pdf`，隔离解包编译 PASS |
| R13 factorial | `162E7EB7...` | 候选范围因子实验 |
| R14 strict audit | `E37B4CEE...` | Text-to-SPL 严格审计 |
| R14 no-GT replay | `CC26567A...` | 无 GT 重放边界 |
| R21 sufficiency | `463794CB...` | 零 API 充分性审计 |
| C009 旧 PDF | `B78BEC58...` | 16 页历史版本，不用于提交 |

---

## 提交前检查清单

- [x] 最终回归测试：55 passed, 16 subtests passed
- [x] main.tex 无禁止过强声明（Gate V1 通过）
- [x] R1.3/R1.4 状态在文档中一致（Gate V2 通过）
- [x] 写入作者、单位、通信作者、邮箱和出版声明
- [x] 写入 Anda Wu 的真实 ORCID；Yonggang Gong 暂不填写（Springer 允许）
- [x] 33 条参考文献均被正文引用，已修正经权威来源确认的元数据错配
- [x] Tectonic 0.17.0 构建最终 PDF；无 Overfull、无越界、字体全部嵌入
- [x] 页数符合 ISPEC 2026：正文 12 页、附录第 13 页起、总计 18 页
- [x] 高清逐页视觉复核通过，可用于提交

## Camera-ready 作者与出版信息

- 第一作者：Anda Wu（武安达），ORCID：`0009-0005-3338-3890`
- 通信作者：Yonggang Gong（龚永罡），ORCID 暂不填写
- 共同单位：School of Computer Science and Artificial Intelligence (School of Cyberspace Security), Beijing Technology and Business University
- 地址：33 Fucheng Road, Haidian District, Beijing 100048, China
- 资助：无外部资助
- 利益冲突：无
- 代码与合成数据：可向通信作者合理申请
- Pilot：不涉及真实人员数据或企业生产日志
- ORCID 规则：只填写已确认的真实编号，不使用示例或虚构编号

---

## 当前状态与后续计划

**当前状态**：诚实可交付版本候选
- R1.3/R1.4 仍标注为 PARTIAL（部分实证解决/错误已纠正）
- R2 已完全解决
- 核心贡献为"条件性路径排序协议"而非"完整系统评估"

**后续研究优先级**（非本次提交范围）：
1. 独立企业捕获与鲁棒性评估（R1.1/R1.2）
2. 完整过滤器 × 排名器全因子实验（R1.3）
3. Schema-disjoint Text-to-SPL 评估（R1.4）
4. 分析员交叉用户研究（R1.5）

---

## English / 英文

### Project Overview

LLM-Trace is a semantic attribution protocol for zero-trust SOC investigations. Given a pre-constructed event-dependency graph, a fixed alert, and an explicit chain start, it uses frozen LLM judgments to improve single-path ranking over deterministic topology controls.

### Key Results (Corrected)

- **F1 = 0.92** (frozen binary LLM) vs **F1 = 0.88** (3 controls) on 20 synthetic campaigns
- +0.04 = 2 wins + 18 ties; empirical p = 0.054 (not statistically significant)
- **Conditional, benchmark-local** — not enterprise generalization or analyst burden reduction

### Reproduction

```bash
# 1. Run regression tests
python -m pytest camera_ready/tests/ -v
# Expected: 55 passed

# 2. View frozen scores
cat 4.3/llm_trace_cache.json | python -m json.tool | head -50

# 3. Build PDF (requires Tectonic or TeX Live)
tectonic llncs_submit/main.tex --outdir llncs_submit/
```

### Submission Deadline

ISPEC 2026 camera-ready: **2026-09-13**（以录用邮件明确日期为准）

---

**Created**: 2026-09-09
**Revision**: C030（六项审稿问题的全文读者自洽整合与重新发布验收）
**Gate V1**: PASS（无禁止过强声明）
**Gate V2**: PASS（R1.3/R1.4 状态一致）
**Gate V3**: PASS（Tectonic 0.17.0 构建；18 页；无 Overfull；字体全部嵌入）
**Tests**: 56/56 PASS
**Figure gate**: PASS（矢量、字体嵌入、300 DPI、灰度、确定性、论文内版面均通过）
**Release status**: PASS（C030 论文源、PDF 和 LaTeX ZIP 已验收；没有新增实验或修改冻结结果；仅剩版权表与上传等人工会务步骤）
