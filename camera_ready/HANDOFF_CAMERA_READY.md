# ISPEC 2026 Camera-Ready Delivery Checklist

**生成时间**: 2026-09-10 (UTC+8)
**工作区**: `F:\llm_trace_exp`
**Revision**: C030（六项审稿问题的全文读者自洽整合与最终发布验收）
**截止日期**: 2026-09-13（以录用邮件明确日期为准）

---

## 一、交付物清单

### 1. 论文 LaTeX 源

| 文件 | 路径 | SHA-256 |
|---|---|---|
| main.tex（非匿名 Camera-ready 正式源） | `llncs_submit/main.tex` | `d39d11ab9c87e857585735598fc77dfdfff03129443709caf041e8f9021a0b9a` |
| Figure 1 矢量正式图 | `llncs_submit/figures/image1.pdf` | `8a73daa3daf34d9b7f203b32c7d4cc94f1f299bd5a12cac547e68118e8a1a2fb` |
| 最终 PDF | `ISPEC2026_LLM_Trace_Camera_Ready.pdf` | `269540261e29fd4ae74feb5fbcd9f583128d2fbe11a87b0a119a1495a07c9f5b` |
| 最小 LaTeX 提交包 | `ISPEC2026_LLM_Trace_LaTeX_Submission.zip` | `1b392a8df05b5bac4670f62c48a420a2f6c86a209154c235e63e0305ac37ec9d` |
| C009 历史版本 | `llncs_submit/FULL_paper_no_TODO.tex` | 参见 REVISION_LEDGER |

**状态**: PASS。正式源、矢量 Figure 1、18 页最终 PDF 和最小 LaTeX ZIP 均已生成并验收；ZIP 已在隔离目录独立解包编译，结果为 18 页且无 `Overfull`。

### 2. 审稿回复

| 文件 | 路径 | 说明 |
|---|---|---|
| 逐条英文回复 | `camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md` | 完整回应 R1.1-R1.5 和 R2 |
| 闭环审计 | `camera_ready/REVIEW_CLOSURE_AUDIT_ZH.md` | 6/6 已回应，证据层面 PARTIAL |
| R1.3/R1.4 现实检查 | `camera_ready/R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md` | 明确 PARTIAL 状态和最低验收条件 |
| 修订分析 | `camera_ready/REVISION_ANALYSIS_ZH.md` | 逐条审稿意见的公平判断 |

### 3. 不可变实验产物

| 产物 | 说明 | SHA-256 |
|---|---|---|
| `synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000` | 主实验（含置换） | 参见 C005 manifest |
| `r13-factorial-full-20260909T1300` | R1.3 候选范围因子 | `162E7EB7...` |
| `r14-strict-audit-20260909T1330` | R1.4 严格 Text-to-SPL 审计 | `E37B4CEE...` |
| `r14-strict-audit-gtfree-20260909T1430` | 无 GT 重放边界 | `CC26567A...` |
| `r21-sol-sufficiency-20260909T1720` | 零 API 充分性审计 | `463794CB...` |
| `r16-boundary-audit-20260909T1600` | R1.3/R1.4 机械边界 | `1B562885...` |

### 4. 回归测试

```
python -m pytest camera_ready/tests/ -v
结果: 56 passed
```

### 5. 项目文档

| 文件 | 说明 |
|---|---|
| `README.md` | 根目录项目说明书（中英文） |
| `REVISION_LEDGER.md` | C000-C030 完整修订账本 |
| `HANDOFF_CAMERA_READY.md` | 本交付清单 |

---

## 二、自动验收门禁结果

### PASS 门禁

| Gate | 标准 | 结果 | 证据 |
|---|---|---|---|
| **Gate 0** | 回归测试 55/55 | ✅ PASS | `55 passed, 16 subtests passed` |
| **Gate V1** | main.tex 无禁止过强声明 | ✅ PASS | 所有"统计显著/企业泛化/pure RAG/DARPA"均在否定上下文中 |
| **Gate V2** | R1.3/R1.4 状态文档一致 | ✅ PASS | 均正确标注为 PARTIAL，无"完全解决"声明 |
| **Gate V3** | LaTeX 编译 + SHA-256 | ✅ PASS | Tectonic 0.17.0；18 页；无 Overfull；字体全部嵌入 |
| **Gate V4** | 页数与视觉版面 | ✅ PASS | 正文 12 页；附录第 13 页起；总计 18 页；逐页复核通过 |
| **Gate V5** | 参考文献完整性 | ✅ PASS | 33 个唯一条目；正文全部引用；已修正确认的元数据错配 |

### 最终构建环境与结果

```
编译器: Tectonic 0.17.0（固定版本便携式程序）
最终 PDF: ISPEC2026_LLM_Trace_Camera_Ready.pdf
总页数: 18
正文页数: 12
附录开始: 第 13 页
参考文献开始: 第 16 页
Overfull: 0
文本越界: 0
未嵌入字体: 0
PDF SHA-256: 7992d8c3a31df4605538ecb6011f56082b8f0b7e2cb4261f072194d87a72c747
```

---

## 三、论文核心状态

### 已解决（PASS）

- **R2 路径代价**: `-log(clip(p))` 正确，代码+重跑+测试完全一致
- **预测/评估分离**: 标签泄漏已消除，候选过滤使用告警相对 lookback
- **结果统一**: 所有主表使用 F1=0.92 vs 0.88，不混用旧缓存
- **主张收窄**: 所有过强声明已撤回或降级

### 部分解决（PARTIAL）

- **R1.3**: 时间窗范围已验证；实体过滤×LLM 交互仍待验证
- **R1.4**: 100%/纯 RAG 历史结果已纠正；跨 schema 泛化仍待验证

### 禁止声称（R2 后仍适用）

| 禁止内容 | 原因 |
|---|---|
| 统计显著（p < 0.05） | p=0.054，不跨阈值 |
| 企业 SOC 泛化 | 无独立企业数据 |
| 端到端图构建 | 只测固定图内路径排序 |
| 100% Text-to-SPL | t=0 首轮 91.0%，有 GT 修复 |
| 减少分析员负担 | 无用户研究 |

---

## 四、提交前待完成项

### P0：必须完成（截止前）

- [x] **作者元数据**：Anda Wu 为第一作者，Yonggang Gong 为唯一通信作者；两人共用北京工商大学单位 1
- [x] **出版声明**：无外部资助、无利益冲突；代码与合成数据可向通信作者合理申请
- [x] **生成式 AI 声明**：披露 Cursor AI 的实质性辅助，作者承担最终责任
- [x] **确认 LNCS 页数限制**：官网要求正文不超过 16 页、总计不超过 20 页；实测正文 12 页、总计 18 页
- [x] **核对参考文献**：33 个唯一条目均被正文引用；已修正权威来源确认的题名、作者、会议和 DOI 错配
- [x] **最终 PDF 构建**：Tectonic 0.17.0 构建成功；程序化检查与高清逐页视觉检查均 PASS

### P1：建议完成

- [x] Anda Wu 已填写真实 ORCID `0009-0005-3338-3890`；Yonggang Gong 暂不填写（允许，不影响通信作者身份）
- [ ] 版权或 License to Publish 声明确认
- [ ] 提交入口上传
- [ ] 补充材料（附录）确认

---

## 五、后续研究建议（非本次提交范围）

| 优先级 | 任务 | 预计工作量 |
|---|---|---|
| 1 | 独立企业捕获与鲁棒性评估 | 4-8 周 |
| 2 | R1.3 完整实体过滤因子实验 | 2-4 周 |
| 3 | R1.4 schema-disjoint Text-to-SPL | 2-4 周 |
| 4 | 分析员用户研究 | 4-8 周 |

---

## 六、交付物位置汇总

```
F:\llm_trace_exp\
├── README.md                          # 项目说明书
├── llncs_submit/
│   ├── main.tex                      # C030 非匿名论文源（SHA256: d39d11ab...）
│   └── figures/image1.pdf            # C029 Figure 1 矢量正式图（SHA256: 8a73daa3...）
├── ISPEC2026_LLM_Trace_Camera_Ready.pdf
├── ISPEC2026_LLM_Trace_LaTeX_Submission.zip
├── camera_ready/
│   ├── C028_NATIVE_LANGUAGE_FIGURE_RELEASE_AUDIT.md
│   ├── C029_AI_PAPER_FIGURE_RELEASE_AUDIT.md
│   ├── C030_REVIEW_INTEGRATION_RELEASE_AUDIT.md
│   ├── figure_design/C029/           # PNG/PDF/SVG、灰度图、论文页预览和设计候选
│   ├── RESPONSE_TO_REVIEWERS_DRAFT.md
│   ├── REVIEW_CLOSURE_AUDIT_ZH.md
│   ├── R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md
│   ├── REVISION_ANALYSIS_ZH.md
│   ├── tests/                        # 56 个测试
│   └── artifacts/                     # 不可变产物
├── codex修改和思考/
│   ├── 06_完整修订账本/REVISION_LEDGER.md  # C000-C030
│   ├── 00_总览与决策/
│   ├── 01_审稿回复/
│   ├── 03_实验与工程证据/
│   └── 04_历史变更manifest/
└── 4.6 reality data/
    └── pilot/                         # Pilot 采集数据
```

---

**更新**: 2026-09-10（六项审稿问题的全文读者自洽整合与最终发布验收）
**Revision**: C030
**统一方案**: 保留全部科学数值与证据边界；删除正文中的审稿编号和版本修订口吻，将现有修改分别落入方法、实验、局限性与结论
**实验状态**: 未新增实验、未重新评分、未修改冻结产物
**验收门禁**: PASS（Acceptance-loop Step 0 第 1 次通过）
**最终科学状态**: R1.1--R1.5 PARTIAL；R2 PASS
