# Mini-Range Ingestion & Correlation Spec (v2.1) — full

## 1. Windows (C11)
| Window | Rule |
|--------|------|
| W_ingest | >= 60 min (recommend 60-90; allow 120) |
| Background before attack | >= 30 min |
| Attack body | minutes, labeled |
| Background after attack | >= 15 min |
| Soft-edge Δt | only after DETACH_TRIGGER; default 600s |
| Checklist align tolerance | +/- 2 min (NOT the ingest window) |

## 2. Event classes — class-internal FULL ingest (C3)
| Class | Source file | action |
|-------|-------------|--------|
| SSH_ACCEPT | bastion/appgw sshd.log | ssh_login |
| SSH_CHANNEL | bastion->appgw sshd | proxy_connect |
| SQL_STMT | postgres.log | db_query |
| FILE_PERM | commands.jsonl (chmod/chown) | permission_change |
| FILE_ARCH | commands.jsonl (tar/zip) | file_archive |
| FILE_XFER | commands.jsonl (scp/curl/wget) | file_transfer |
| STAGE_PUBLIC | commands.jsonl (mv/cp to webroot) | stage_to_public_web |
| DETACH_TRIGGER | commands.jsonl (crontab/at/nohup) | job_schedule/process_detach |

Out-of-class: drop + count `lines_dropped_by_class`.

## 3. Field layers (C8)
| Layer | Fields | Use |
|-------|--------|-----|
| L0 | raw line / JSON | audit |
| L1 corr_* | ssh_connection, pid, user, client host/port, pg backend pid, session_hint | HARD edges only |
| L2 LLM | timestamp, user, action, command[:200], src, dst | engine prompt |

Drop decorative fields without correlation role; NEVER drop L1 keys before linking.

## 4. Edge rules (C7/C12)
1. Hard: session/pid/port/backend alignment only.
2. Soft: ONLY if DETACH_TRIGGER node exists; link trigger -> same user+host within Δt; `edge_type=soft`.
3. Forbid global time+user cartesian edges.
4. Isolated attack nodes without trigger: keep event, no edge, count `coverage_gap`.
5. LLM never creates edges.

## 5. Pipeline anti-cheat (C3)
1. ingest_window: no GT
2. annotate_gt: post-hoc labels only
3. Proof: delete checklist attack row => event remains, is_attack false
4. manual_edge_fixes must be 0

## 6. Hub gate (C4)
Shared appgw/db degree >= 3x linear baseline OR absolute threshold set after calibrate.
Record hub_id, overlap_seconds, benign_job_id in meta.json.

## 7. Playbooks (C13)
- P1: contractor path with curl/cp egress ok
- P2: near-path tar poison `/var/log/app/` vs `/var/log/app/../secret/`
- P3: mechanism OOD — mv tarball to `/var/www/html/assets/` (no explicit egress tool as GT v6)
- No score gate that LLM must prune P2 (C9)

## 8. Metrics tables required
lines_seen, lines_ingested, lines_dropped_by_class,
link_attempted, link_succeeded, link_fail_rate,
n_soft_edges, soft_ratio, coverage_gap_nodes,
hub_degree, background_minutes, manual_edge_fixes(=0),
attack_events, benign_events
