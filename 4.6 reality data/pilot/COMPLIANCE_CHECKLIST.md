# Mini-Range 方案逐点对照清单（严格执行，勿漏）

## 总约束
| ID | 要求 | 状态 |
|----|------|------|
| C1 | 不改 generate_dataset / 不覆盖主 cache | PASS（FREEZE_MAIN；cache=`llm_trace_cache_pilot.json`） |
| C2 | 落在 4.6 reality data/ | PASS |
| C3 | 解析禁红队白名单；is_attack 后验 | PASS（ingest/annotate 分离） |
| C4 | 共享 hub 高出入度门禁 | PASS（max_deg=84；ACCEPTANCE_HUB_CALIBRATION 保留标定说明） |
| C5 | Mini-Range 措辞；禁 SOC/零样本宣称 | PASS |
| C6 | 同引擎边级 F1；分表 | PASS（Watson/Captain/LLM 写入 results_pilot.csv） |
| C7 | 默认仅 L1 硬边 | PASS |
| C8 | corr 保留构图；LLM 可降维 | PASS |
| C9 | 无神 Case 分数门禁 | PASS |
| C10 | F1 隙可证归因 | PARTIAL（e2e hub 短路；waypoint F1 主报；Note 已标） |
| C11 | 摄入≥60min；前≥30 后≥15 | PASS |
| C12 | soft 仅 DETACH_TRIGGER | PASS（本轮 soft_ratio=0） |
| C13 | P3 机制级 Web 暂存 | PASS |

## Step
| Step | 要求 | 状态 |
|------|------|------|
| 0 | 冻结+SCOPE+§5.x锚点 | PASS |
| 1 | compose+采集+时钟+三跳验收 | PASS |
| 2 | SPEC+模板+ingest自检 | PASS |
| 3 | 长周期 hub 碰撞良性 | PASS |
| 4 | P1/P2/P3 | PASS |
| 5 | ingest/annotate/graph/anticheat | PASS（anticheat pass=true） |
| 6 | 评测三引擎 | PASS |
| 7 | 论文写入 | FAIL（未做） |
| 8 | 审稿预演 | FAIL（未做） |

## Gate evidence
`python scripts/gate_check.py --step all` → EXITALL=0（0–6）

## results_pilot.csv（摘要）
| Pilot | F1_Watson | F1_Captain | F1_LLM(waypoint) | FP_Cap→FP_LLM | hub_max_deg |
|-------|-----------|------------|------------------|---------------|-------------|
| p1 | ~0 | 0.0086 | 0.60 | 1621→0 | 84 |
| p2 | ~0 | 0.0205 | 0.50 | 573→0 | 84 |
| p3 | ~0 | 0.0054 | 0.50 | 2206→0 | 84 |

F1_LLM_e2e=0：单段 start→alert 被 hub 短路（2 边），与加长 GT 链错位；主报 waypoint_mle。
