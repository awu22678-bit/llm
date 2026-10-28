# -*- coding: utf-8 -*-
from docx import Document
from docx.oxml.ns import qn
import zipfile
import re
import os

SRC = r"f:\llm_trace_exp\LLM_Trace_EI_Conference_Paper_v22.docx"
OUT = r"f:\llm_trace_exp\scripts\_v27_inventory.md"

doc = Document(SRC)
paras = list(doc.paragraphs)
para_count = len(paras)

merged_heads = []
seen = set()
for i, para in enumerate(paras):
    style = (para.style.name if para.style else "") or ""
    text = para.text.strip()
    if not text:
        continue
    kind = None
    if style.startswith("Heading") or style.startswith("标题") or "Heading" in style:
        kind = "style"
    pPr = para._p.pPr
    if kind is None and pPr is not None and pPr.find(qn("w:outlineLvl")) is not None:
        kind = "outline"
    if kind is None and (text == "摘要" or (text.startswith("摘要") and len(text) < 20)):
        kind = "heuristic"
    if kind:
        key = (i, text)
        if key not in seen:
            seen.add(key)
            merged_heads.append((kind, i, style, text))

fig_caps = []
tbl_caps = []
for i, para in enumerate(paras):
    text = para.text.strip()
    if not text:
        continue
    if re.match(r"^图\s*\d+", text) or re.match(r"^(Figure|Fig\.?)\s*\d+", text, re.I):
        fig_caps.append(text)
    if (
        re.match(r"^表\s*\d+", text)
        or re.match(r"^表\s*[A-Za-z]\d+", text)
        or re.match(r"^Table\s*\d+", text, re.I)
    ):
        tbl_caps.append(text)

media = sorted(n for n in zipfile.ZipFile(SRC).namelist() if n.startswith("word/media/"))
all_text = "\n".join(p.text for p in paras)
heading_texts = [m[3] for m in merged_heads]


def present(kw):
    if kw.isascii():
        in_h = any(re.search(re.escape(kw), h, re.I) for h in heading_texts)
        in_b = bool(re.search(re.escape(kw), all_text, re.I))
    else:
        in_h = any(kw in h for h in heading_texts)
        in_b = kw in all_text
    return in_h, in_b, in_h or in_b


flags = {
    kw: dict(zip(["in_heading", "in_body", "exists"], present(kw)))
    for kw in ("pilot", "真采", "反事实", "T1b")
}

rename_pat = re.compile(r"(WATSON|Watson|Captain|SIEM)", re.I)
p1_rename = []
for text in tbl_caps:
    hits = rename_pat.findall(text)
    if hits:
        uniq = sorted(set(hits), key=str.lower)
        p1_rename.append((text, uniq))

fig_nums = sorted({int(m) for t in fig_caps for m in re.findall(r"^图\s*(\d+)", t)})
media_n = len(media)

section_snippets = {}
for kw in ("pilot", "真采", "反事实", "T1b"):
    hits = []
    for i, para in enumerate(paras):
        t = para.text.strip()
        if not t:
            continue
        ok = bool(re.search(re.escape(kw), t, re.I)) if kw.isascii() else (kw in t)
        if ok:
            hits.append((i, t[:160]))
        if len(hits) >= 8:
            break
    section_snippets[kw] = hits

tokens = set()
for text, _ in p1_rename:
    for m in re.finditer(r"(?:SIEM|WATSON|Watson|Captain)(?:-[A-Za-z0-9_]+)?", text):
        tokens.add(m.group(0))

lines = []
lines.append("# v22 Structural Inventory (zero-deletion EN translation)")
lines.append("")
lines.append(f"- Source: `{SRC}`")
lines.append(f"- Paragraphs: **{para_count}**")
lines.append(f"- Images in `word/media`: **{media_n}**")
lines.append(f"- Section headings (merged): **{len(merged_heads)}**")
lines.append(
    f"- Figure captions: **{len(fig_caps)}** "
    f"(numbers present: {fig_nums}; note: 图2 caption absent; media={media_n})"
)
lines.append(f"- Table captions (incl. 表A*): **{len(tbl_caps)}**")
lines.append(f"- P1 rename table captions: **{len(p1_rename)}**")
lines.append("")
lines.append("## 1. Section headings")
lines.append("")
for kind, idx, style, text in merged_heads:
    lines.append(f"- [{kind}|p{idx}|{style}] {text}")
lines.append("")
lines.append("## 2. Figure captions")
lines.append("")
if not fig_caps:
    lines.append("- (none)")
else:
    for t in fig_caps:
        lines.append(f"- {t}")
lines.append("")
lines.append(
    "- NOTE: 图2 has no caption paragraph; body/appendix references 图2 historically. "
    f"Media count={media_n} vs caption count={len(fig_caps)}."
)
lines.append("")
lines.append("## 3. Table captions")
lines.append("")
for t in tbl_caps:
    lines.append(f"- {t}")
lines.append("")
lines.append("## 4. Counts")
lines.append("")
lines.append("| Metric | Count |")
lines.append("|---|---|")
lines.append(f"| Paragraphs | {para_count} |")
lines.append(f"| word/media images | {media_n} |")
lines.append(f"| Headings | {len(merged_heads)} |")
lines.append(f"| Figure captions | {len(fig_caps)} |")
lines.append(f"| Table captions | {len(tbl_caps)} |")
lines.append("")
lines.append("### Media files")
lines.append("")
for m in media:
    lines.append(f"- `{m}`")
lines.append("")
lines.append("## 5. Keyword / section presence")
lines.append("")
lines.append("| Keyword | In heading | In body | Exists |")
lines.append("|---|---|---|---|")
for kw, v in flags.items():
    lines.append(
        "| {kw} | {ih} | {ib} | {ex} |".format(
            kw=kw, ih=v["in_heading"], ib=v["in_body"], ex=v["exists"]
        )
    )
lines.append("")
lines.append("### Matching snippets (up to 8 each)")
lines.append("")
for kw, hits in section_snippets.items():
    lines.append(f"#### {kw}")
    if not hits:
        lines.append("- (none)")
    else:
        for idx, t in hits:
            lines.append(f"- p{idx}: {t}")
    lines.append("")
lines.append("## 6. P1 rename candidates in table captions (WATSON/Captain/SIEM)")
lines.append("")
if not p1_rename:
    lines.append("- (none)")
else:
    for text, hits in p1_rename:
        lines.append(f"- hits={hits}: {text}")
lines.append("")
lines.append("### Unique display-name tokens")
lines.append("")
if not tokens:
    lines.append("- (none)")
else:
    for t in sorted(tokens):
        lines.append(f"- `{t}`")
lines.append("")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(OUT)
print(
    "paras={paras} media={media} headings={heads} figs={figs} tbls={tbls} p1={p1} "
    "pilot={pilot} zhenchai={zc} fanshishi={fs} T1b={t1b}".format(
        paras=para_count,
        media=media_n,
        heads=len(merged_heads),
        figs=len(fig_caps),
        tbls=len(tbl_caps),
        p1=len(p1_rename),
        pilot=flags["pilot"]["exists"],
        zc=flags["真采"]["exists"],
        fs=flags["反事实"]["exists"],
        t1b=flags["T1b"]["exists"],
    )
)
print("TOKENS", sorted(tokens))
