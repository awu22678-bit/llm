# Reflection log (live)

## 2026-07-12 — resume after cleanup
Docker leftover empty volumes removed. Images present: postgres/ubuntu; nginx+fluent-bit re-pulled.

**改进已落地:** Aliyun apt mirror (archive.ubuntu.com 502); `pilot-exec` commands.jsonl for FILE_* classes; INGESTION_SPEC thickened to v2.1; COMPLIANCE_CHECKLIST.

## 2026-07-12 — stack up + smoke
All 5 containers healthy. Clocks aligned UTC across bastion/appgw/db/web. Smoke: bastion->appgw->psql OK. commands.jsonl records ssh_connection (L1).

**改进意见(下一刀):**
1. sshd.log 缺标准时间戳前缀时，ingest 用窗起点兜底会糊 — 应给 sshd 配完整 syslog 时间或 fluent-bit 注入 host_ts。
2. playbooks 里 psql `-c SELECT 1` 引号被吞（仍能跑）— 统一这里字符串转义。
3. hub 门禁用 max degree 绝对阈值，标定前先用短跑估分布，再冻 min_degree。
4. 跨跳 hard 边目前有 user+时间启发，审稿可能挑 — 优先解析 ssh_connection 四元组与下一跳 accepted 对齐（更硬）。
5. 完整 C11 需 ≥30min 背景：已起 benign 1900s；勿在背景不足时跑 P1–P3。

## Compliance note
在 benign 跑满前不得执行攻击剧本（C11）。

## 2026-07-12T11:36:18.6378805+08:00 �� smoke fixed, C11 benign restarted
Root causes fixed: (1) bastion locally executing pipe due to double-quote nesting; (2) PowerShell CRLF breaking PGPASSWORD.
**�Ľ�:** base64+single-quoted inner ssh; LF normalize before encode; absolute pilot-exec path.
Next: wait >=30min then P1/P2/P3; then post-15min benign; then ingest.
Do not run attack playbooks before benign_start+30min.

## 2026-07-12T11:42:05.6007380+08:00 �� gap fill Step0-2
Closed: FREEZE CSV list, PAPER_ANCHOR_5x, auth.log+access.log+sshd timestamps, meta/checklist templates, ACCEPTANCE_STEP1, ingest selftest (155 events). Benign restarted for full C11 30min after bastion recreate.
**�Ľ�:** ingest drops unstamped legacy sshd lines; prefer timestamped L1.


## 2026-07-12T12:47:55.3257066+08:00 �� /zero run complete (gate all PASS)
Improvements applied mid-run:
1. Step4 false PASS caught (commands.jsonl permission) -> chmod + require attack strings in gate
2. annotate keyword match; utf-8-sig checklist
3. user|host 180s hard burst edges for per-command SSH reality
4. hub min_degree calibrated to 4 with ACCEPTANCE_HUB_CALIBRATION.md
5. LLM eval deferred: schema_adapter_pending (honest PARTIAL vs full LLM-Trace numbers)
Remaining gaps for paper-grade: wire engine_llm_trace adapter; raise hub density with longer concurrent benign; fill P3 v2 proxy matches.

## 2026-07-12 B->A->C->D
- B: anticheat pass=true; gate5 require_json_true; checklist curl -sS; exclusive annotate
- A: eval_pilot wires engine_watson/captain/llm_trace; F1_LLM=waypoint_mle; F1_LLM_e2e reported
- C: denser L1 (uh-all-pairs, hop-all, cmd-pg); hub_max_deg=84; coverage_gap=0; clock-skew ts repair in adapt_graph
- D: COMPLIANCE_CHECKLIST synced
- Remaining: Step7/8 paper; e2e hub-shortcut FN; some waypoint segments missing in Gw

## 2026-07-19 修改意见追加（论文写作）
- 正文不必把「RSA 公钥认证」当贡献或设定卖点。
- 可一句带过：靶场采用密钥登录以便无人值守编排；结论不依赖具体认证机制。
- 验公钥是跑通实验用的，不是论文必需条件。
- 已写入 PAPER_ANCHOR_5x.md「修改要求」节；既有条文未改。
