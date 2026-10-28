"""Pre-compute D_BASE embeddings with BGE-m3 and save to disk.
Run once: python precompute_dpr.py
Subsequent experiment runs load from .npy files (no sentence_transformers needed).
"""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'

import numpy as np
from sentence_transformers import SentenceTransformer

D_BASE = {
    "splunk": [
        "越权排查必须包含 action 字段过滤，禁止无条件全量拉取。",
        "时序行为查询必须以 search 开头，管道符|后跟 stats/eval 等算子。",
        "跨系统关联查询必须通过 account_id 或 user 字段做等值 JOIN。",
        "高危提权操作必须过滤 action=sudo 或 command 包含 chmod/rm 等关键字。",
        "时间范围参数必须使用 earliest/latest，禁止裸字符串时间描述。",
    ],
    "sql": [
        "查询过期账号必须限制 status='expired' 或 status='过期'，禁止模糊匹配。",
        "部门过滤必须使用 department 字段精确等值匹配，禁止 LIKE 模糊查询。",
        "聚合统计必须配合 GROUP BY，禁止在 WHERE 中做数量过滤代替分组。",
        "跨表关联必须通过 account_id 或 ticket_no 字段，禁止笛卡尔积。",
        "工单关联查询必须限制 ticket_no 字段，避免全量扫描。",
    ],
}

print("Loading BGE-m3...", flush=True)
enc = SentenceTransformer('BAAI/bge-m3')
print("Model loaded.", flush=True)

for db_type, texts in D_BASE.items():
    vecs = enc.encode(texts, normalize_embeddings=True)
    np.save(f"dpr_{db_type}.npy", vecs)
    print(f"Saved dpr_{db_type}.npy  shape={vecs.shape}", flush=True)

# Save texts as JSON for reference
with open("dpr_texts.json", "w", encoding="utf-8") as f:
    json.dump(D_BASE, f, ensure_ascii=False, indent=2)

print("Done. Run run_hetero_exp.py now.", flush=True)
