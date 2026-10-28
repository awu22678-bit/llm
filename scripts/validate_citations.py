# -*- coding: utf-8 -*-
import json
import re
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REFS = os.path.join(ROOT, "references", "ei_references_curated.json")
BUILD = os.path.join(ROOT, "scripts", "build_ei_v10.py")


def extract_cites_in_order(src):
    order = []
    for m in re.finditer(r"(?:cites=\[([^\]]+)\]|\(\"[^\"]*\",\s*\[([^\]]+)\]\))", src):
        grp = m.group(1) or m.group(2)
        nums = [int(x) for x in re.findall(r"\d+", grp)]
        order.extend(nums)
    return order


def main():
    with open(REFS, encoding="utf-8") as f:
        n = len(json.load(f))
    with open(BUILD, encoding="utf-8") as f:
        src = f.read()
    order = extract_cites_in_order(src)
    used = sorted(set(order))
    max_seen = 0
    ok = True
    for c in order:
        if c > max_seen + 1:
            print(f"ORDER FAIL: [{c}] appears before first [{max_seen + 1}]")
            ok = False
            break
        max_seen = max(max_seen, c)
    missing = [i for i in range(1, n + 1) if i not in used]
    print("total refs:", n)
    print("unique cited:", used)
    if missing:
        print("MISSING:", missing)
        ok = False
    if ok and not missing:
        print("OK: sequential 1..%d, all cited" % n)
    return 0 if ok and not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
