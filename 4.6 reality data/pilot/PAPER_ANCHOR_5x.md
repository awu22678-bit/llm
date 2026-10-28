# Paper anchor — §5.x Mini-Range Engineering Pilot

Status: inserted in `LLM_Trace_EI_Conference_Paper_v18.docx` as §5.10 + 表17 (do not claim SOC validation).

## Suggested heading
5.x Mini-Range Engineering Pilot (n=3)

## Must include
1. Purpose: same-schema real capture migration; does not replace synthetic main results.
2. Range: docker-compose bastion/appgw/db/web; shared host clock; unified JSON collection.
3. Causality: L1 session/port hard edges; soft edges only after DETACH_TRIGGER.
4. Traffic: >=60min ingest; >=30min pre-attack benign; >=15min post; hub collision; P2 near-path poison; P3 stage_to_public_web.
5. Table: Pilot |V| |E| hub_deg link_fail FP_cap F1_cap **F1_LLM(=e2e)** F1_LLM_waypoint (+ soft_ratio, coverage_gap). Primary metric matches synthetic start→alert e2e; waypoint is supplement.
6. Limits: n=3; not enterprise desensitized SOC; no UEBA topology; no zero-shot claim. e2e uses hub-shortcut prune (non-checklist proxy edges dropped); declare in text.

## Abstract/conclusion half-sentence (template)
另在自建 Mini-Range Engineering Pilot（n=3，含共享咽喉并发、会话级硬因果与机制级外传变体）上验证管线可迁移性；主结论仍锚定合成基准。

## Evidence triangle
- Synthetic 20 campaigns = main
- DARPA slice = syscall negative control
- Mini-Range = same-layer real-capture pilot

## 修改要求（追加，不改既有条文）
1. 正文不必把「RSA 公钥认证」当贡献或设定卖点。
2. 可一句带过：靶场采用密钥登录以便无人值守编排；结论不依赖具体认证机制。
3. 验公钥是跑通实验用的，不是论文必需条件。
4. Mini-Range 报告边级路径/路点准确率；不定责自然人、不做 IdP 归因。
5. e2e 曾因同秒戳与 hub 旁路失败；修复为图侧时间序修复 + 非 checklist proxy 短路剪枝（正文须声明，禁止冒充无约束 e2e）。
