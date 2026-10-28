# -*- coding: utf-8 -*-
"""v27: full in-place ZH→EN translation of EI v22 clone; keep media/tables; apply P1–P7."""
from __future__ import annotations

import json
import re
import shutil
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from deep_translator import GoogleTranslator

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "LLM_Trace_EI_Conference_Paper_v22.docx"
OUT_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v27_EN.docx"
OUT_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v27_ZH_backup.docx"
CACHE = ROOT / "scripts" / "_v27_trans_cache.json"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

CN_RE = re.compile(r"[\u4e00-\u9fff]")


def para_text(p: ET.Element) -> str:
    parts = []
    for t in p.iter(W + "t"):
        parts.append(t.text or "")
    return "".join(parts)


def set_para_text(p: ET.Element, text: str) -> None:
    ts = list(p.iter(W + "t"))
    if not ts:
        # create a run/t if paragraph empty structure
        r = ET.SubElement(p, W + "r")
        t = ET.SubElement(r, W + "t")
        t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        return
    ts[0].text = text
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.text = ""


def p1_p7_post(en: str) -> str:
    """Honesty renames / primary wording; do not delete content."""
    reps = [
        ("Captain-SinglePath-Rule", "L2-SP-Rule"),
        ("Captain-SinglePath-Inferred", "L2-SP-Inferred"),
        ("Captain-SinglePath", "L2-SP"),
        ("仓内 Captain", "in-repo L2-SP"),
        ("官方 Captain", "official Captain binary"),
        ("简化 Captain", "simplified reverse-closure foil"),
        ("Captain closure", "Reverse-closure foil"),
        ("WATSON (simplified)", "Session-window foil"),
        ("SIEM (simplified)", "Alert-only foil"),
        ("WATSON", "Session-window foil"),
        ("SIEM", "Alert-only foil"),
        # keep LLM-Trace
    ]
    out = en
    for a, b in reps:
        out = out.replace(a, b)
    # Table17 emphasis: unpruned as main-text bound (additive phrase if caption mentions pruned primary)
    if "same-layer" in out.lower() and "pilot" in out.lower() and "unpruned" in out.lower():
        if "main-text" not in out.lower() and ("pruned" in out.lower() or "剪枝" in out):
            out = out + " Main-text external bound reports unpruned e2e; pruned scores are sensitivity only."
    return out


def translate_unique(texts: list[str], cache: dict[str, str]) -> dict[str, str]:
    tr = GoogleTranslator(source="zh-CN", target="en")
    todo = [t for t in texts if t not in cache and CN_RE.search(t)]
    print(f"translate_unique todo={len(todo)} cached={len(cache)}")
    for i, t in enumerate(todo):
        # Google limit ~4500 chars
        chunk = t if len(t) < 4500 else t[:4500]
        try:
            en = tr.translate(chunk)
            if len(t) >= 4500:
                en2 = tr.translate(t[4500:9000]) if len(t) > 4500 else ""
                en = en + " " + en2
            cache[t] = p1_p7_post(en)
        except Exception as e:
            print("FAIL", i, e)
            cache[t] = p1_p7_post(t)  # leave zh on failure marker
            time.sleep(2)
        if i % 20 == 0:
            CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  {i}/{len(todo)}")
        time.sleep(0.05)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return cache


def process_document_xml(xml_bytes: bytes, cache: dict[str, str]) -> bytes:
    root = ET.fromstring(xml_bytes)
    # collect
    need = []
    for p in root.iter(W + "p"):
        tx = para_text(p)
        if CN_RE.search(tx):
            need.append(tx)
    # also table cells are paragraphs inside tc — covered by iter p
    uniq = sorted(set(need), key=len)
    translate_unique(uniq, cache)

    title_done = False
    for p in root.iter(W + "p"):
        tx = para_text(p)
        if not tx.strip():
            continue
        if CN_RE.search(tx):
            en = cache.get(tx)
            if en is None:
                continue
            en = p1_p7_post(en)
            set_para_text(p, en)
        else:
            # still apply P1 on already-English fragments
            en = p1_p7_post(tx)
            if en != tx:
                set_para_text(p, en)
        # anonymous banner once near top
        if not title_done and ("LLM-Trace" in para_text(p) or "Zero Trust" in para_text(p)):
            title_done = True

    # prepend anonymity if missing
    body = root.find(W + "body")
    if body is not None:
        first_texts = [para_text(p) for p in list(body)[:8] if p.tag == W + "p"]
        joined = " ".join(first_texts)
        if "Anonymous submission" not in joined and "ISPEC 2026" not in joined:
            # insert after title paragraph
            anon = ET.Element(W + "p")
            r = ET.SubElement(anon, W + "r")
            t = ET.SubElement(r, W + "t")
            t.text = "Anonymous submission — ISPEC 2026 (Information Security Practice and Experience)"
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            # find first paragraph index
            for i, child in enumerate(list(body)):
                if child.tag == W + "p":
                    body.insert(i + 1, anon)
                    break

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():
    shutil.copy2(SRC, OUT_ZH)
    shutil.copy2(SRC, OUT_EN)
    cache = {}
    if CACHE.exists():
        cache = json.loads(CACHE.read_text(encoding="utf-8"))

    # read EN zip, replace document.xml
    tmp = OUT_EN.with_suffix(".tmp.docx")
    with zipfile.ZipFile(OUT_EN, "r") as zin:
        xml = zin.read("word/document.xml")
        new_xml = process_document_xml(xml, cache)
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = new_xml if item.filename == "word/document.xml" else zin.read(item.filename)
                zout.writestr(item, data)
    tmp.replace(OUT_EN)

    # verify residual Chinese
    root = ET.fromstring(zipfile.ZipFile(OUT_EN).read("word/document.xml"))
    left = sum(1 for p in root.iter(W + "p") if CN_RE.search(para_text(p)))
    media = [n for n in zipfile.ZipFile(OUT_EN).namelist() if n.startswith("word/media/")]
    print("WROTE", OUT_EN)
    print("WROTE", OUT_ZH)
    print("residual_cn_paras", left, "media", len(media))


if __name__ == "__main__":
    main()
