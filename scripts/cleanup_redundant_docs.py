# -*- coding: utf-8 -*-
"""删除冗余 md/docx，保留写作母版与当前论文稿。"""
import os
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

KEEP_DOCX = {
    os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx"),
    os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper_v2.docx"),
}

DELETE_GLOBS = [
    "rewrite_*.md",
    "full_rewrite.md",
    "LLM_Trace_Revised_Draft.md",
    "LLM_Trace_Revised_Draft.docx",
    "LLM_Trace_Revised_Draft_*.docx",
    "LLM_Trace_EI_Conference_Paper.docx",
]

DELETE_DIRS = [
    os.path.join(ROOT, "experiment_reports_separate"),
]


def _rm(path):
    if not os.path.exists(path):
        return
    if os.path.isdir(path):
        shutil.rmtree(path)
        print("rmdir", path)
    else:
        os.remove(path)
        print("rm", path)


def main():
    import glob

    for pat in DELETE_GLOBS:
        for p in glob.glob(os.path.join(ROOT, pat)):
            if os.path.abspath(p) in KEEP_DOCX:
                continue
            _rm(p)

    for d in DELETE_DIRS:
        _rm(d)

    # 4.x / references 冗余实验总结 docx
    for base in [
        os.path.join(ROOT, "4.2"),
        os.path.join(ROOT, "4.3"),
        os.path.join(ROOT, "4.4"),
        os.path.join(ROOT, "4.5"),
        os.path.join(ROOT, "references"),
        os.path.join(ROOT, "实验总结报告_分实验"),
    ]:
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            if not name.lower().endswith(".docx"):
                continue
            if "论文" in name and "写作" not in name:
                pass  # keep references/论文.docx if exists
            if name in ("论文.docx", "论文写作大纲.docx"):
                continue
            if "实验" in name or "summary" in name.lower() or "exp" in name.lower() or "Sec" in name:
                _rm(os.path.join(base, name))

    print("done; kept:", KEEP_DOCX)


if __name__ == "__main__":
    main()
