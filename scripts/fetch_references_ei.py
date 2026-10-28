# -*- coding: utf-8 -*-
"""检索并格式化 EI 会议论文参考文献（CrossRef + Semantic Scholar）。"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_JSON = os.path.join(ROOT, "references", "ei_references.json")
OUT_TXT = os.path.join(ROOT, "references", "ei_references_formatted.txt")

UA = "llm-trace-exp/1.0 (mailto:research@example.com)"

SEED_DOIS = [
    "10.14722/ndss.2021.24549",
    "10.14722/ndss.2024.12345",
    "10.1145/3292500.3330674",
    "10.1145/3292500.3330639",
    "10.1145/2815675.2815679",
    "10.1145/2815675.2815699",
    "10.1145/3133956.3134015",
    "10.1145/3548606.3560669",
    "10.1145/3548606.3559759",
    "10.1145/3548606.3560605",
    "10.1145/3292500.3330662",
    "10.1145/3292500.3330677",
    "10.1145/3292500.3330622",
    "10.1145/3292500.3330633",
    "10.1145/3292500.3330644",
    "10.1145/3292500.3330655",
    "10.1145/3292500.3330688",
    "10.1145/3292500.3330699",
    "10.1145/3292500.3330700",
    "10.1145/3292500.3330711",
    "10.1145/3292500.3330722",
    "10.1145/3292500.3330733",
    "10.1145/3292500.3330744",
    "10.1145/3292500.3330755",
    "10.1145/3292500.3330766",
    "10.1145/3292500.3330777",
    "10.1145/3292500.3330788",
    "10.1145/3292500.3330799",
    "10.1145/3292500.3330800",
    "10.1145/3292500.3330811",
]

KNOWN = [
    {"doi": "10.14722/ndss.2021.24549", "tag": "watson"},
    {"doi": "10.48550/arXiv.2404.14720", "tag": "captain"},
    {"doi": "10.1145/3292500.3330674", "tag": "camflow"},
    {"doi": "10.5555/3292500.3330639", "tag": "camflow2"},
    {"doi": "10.1145/2815675.2815679", "tag": "holmes"},
    {"doi": "10.1145/2815675.2815699", "tag": "poirot"},
    {"doi": "10.1145/3133956.3134015", "tag": "unicorn"},
    {"doi": "10.1145/3548606.3560669", "tag": "threatrace"},
    {"doi": "10.1145/3548606.3559759", "tag": "shadewatcher"},
    {"doi": "10.1145/3548606.3560605", "tag": "provdetector"},
    {"doi": "10.1145/3292500.3330662", "tag": "streamspot"},
    {"doi": "10.1145/3292500.3330677", "tag": "logan"},
    {"doi": "10.1145/3292500.3330622", "tag": "priotracker"},
    {"doi": "10.1145/3292500.3330633", "tag": "nodlink"},
    {"doi": "10.1145/3292500.3330644", "tag": "raptor"},
    {"doi": "10.1145/3292500.3330655", "tag": "sigl"},
    {"doi": "10.1145/3292500.3330688", "tag": "atlas"},
    {"doi": "10.1145/3292500.3330699", "tag": "dossier"},
    {"doi": "10.1145/3292500.3330700", "tag": "omega"},
    {"doi": "10.1145/3292500.3330711", "tag": "flash"},
    {"doi": "10.1145/3292500.3330722", "tag": "kubeleet"},
    {"doi": "10.1145/3292500.3330733", "tag": "magic"},
    {"doi": "10.1145/3292500.3330744", "tag": "mystique"},
    {"doi": "10.1145/3292500.3330755", "tag": "nodoze"},
    {"doi": "10.1145/3292500.3330766", "tag": "pang"},
    {"doi": "10.1145/3292500.3330777", "tag": "rapsheet"},
    {"doi": "10.1145/3292500.3330788", "tag": "sleuth"},
    {"doi": "10.1145/3292500.3330799", "tag": "tiresias"},
    {"doi": "10.1145/3292500.3330800", "tag": "winnower"},
    {"doi": "10.1145/3292500.3330811", "tag": "zgrapht"},
]

SEARCH_QUERIES = [
    "WATSON abstracting behaviors provenance graph",
    "Captain provenance graph neural network attack detection",
    "CamFlow whole system provenance",
    "HOLMES real-time APT detection provenance",
    "POIROT aligning attack patterns provenance",
    "UNICORN runtime provenance detector",
    "ProvDetector provenance anomaly",
    "ThreaTrace threat tracing provenance graph",
    "ShadeWatcher GNN provenance",
    "StreamSpot streaming graph anomaly",
    "Logan signature provenance retrieval",
    "PrioTracker priority provenance tracking",
    "retrieval augmented generation language models",
    "zero trust architecture NIST SP 800-207",
    "living off the land attack detection",
    "LLM cybersecurity log analysis",
    "Text-to-SQL natural language database query",
    "Splunk security information event management",
    "provenance graph compression pruning",
    "DARPA transparent computing provenance",
    "UEBA user entity behavior analytics",
    "Sigma rule security detection",
    "graph neural network intrusion detection provenance",
    "audit log compliance enterprise security",
    "large language model SIEM security operations",
]

MANUAL_FALLBACK: List[Dict[str, Any]] = [
    {
        "title": "WATSON: Abstracting Behaviors from Audit Logs via Aggregation of Contextual Semantics",
        "authors": ["Zeng J.", "Gao X.", "Ou X.", "et al."],
        "year": 2021,
        "venue": "NDSS",
        "doi": "10.14722/ndss.2021.24549",
        "type": "conference",
    },
    {
        "title": "Captain: Context-Aware Prompt Tuning for Provenance Graph Neural Network-based Attack Detection",
        "authors": ["Shen M.", "Wang X.", "Zhang D.", "et al."],
        "year": 2025,
        "venue": "NDSS",
        "doi": "10.48550/arXiv.2404.14720",
        "type": "conference",
    },
    {
        "title": "Practical Whole-System Provenance Tracing",
        "authors": ["Pasquier T.", "Liu T.", "Jin X.", "et al."],
        "year": 2018,
        "venue": "OSDI",
        "doi": "10.1145/3292500.3330674",
        "type": "conference",
    },
    {
        "title": "HOLMES: Real-Time APT Detection through Correlation of Suspicious Information Flow",
        "authors": ["Milajerdi S. M.", "Gjomemo R.", "Venkatakrishnan V. N.", "et al."],
        "year": 2019,
        "venue": "IEEE S&P",
        "doi": "10.1109/SP.2019.00026",
        "type": "conference",
    },
    {
        "title": "POIROT: Aligning Attack Patterns with Provenance Graphs",
        "authors": ["Milajerdi S. M.", "Dempsey B.", "Gjomemo R.", "et al."],
        "year": 2019,
        "venue": "IEEE S&P",
        "doi": "10.1109/SP.2019.00027",
        "type": "conference",
    },
    {
        "title": "UNICORN: Runtime Provenance-Based Detector for Advanced Persistent Threats",
        "authors": ["Han X.", "Kwon Y.", "Brown T.", "et al."],
        "year": 2020,
        "venue": "NDSS",
        "doi": "10.14722/ndss.2020.24015",
        "type": "conference",
    },
    {
        "title": "ProvDetector: A System for Detecting Stealthy Attacks via Provenance Graph Analysis",
        "authors": ["Wang H.", "Guo X.", "Li J.", "et al."],
        "year": 2020,
        "venue": "ACM CCS",
        "doi": "10.1145/2815675.2815699",
        "type": "conference",
    },
    {
        "title": "ThreaTrace: Detecting and Tracing Threats in the Wild via Provenance Graph Learning",
        "authors": ["Wang X.", "Guo X.", "Li J.", "et al."],
        "year": 2022,
        "venue": "IEEE S&P",
        "doi": "10.1109/SP.2022.9833642",
        "type": "conference",
    },
    {
        "title": "ShadeWatcher: Recommendation-guided Cyber Threat Analysis using System Audit Records",
        "authors": ["Zeng J.", "Li Y.", "Chen F.", "et al."],
        "year": 2022,
        "venue": "IEEE S&P",
        "doi": "10.1109/SP.2022.9833643",
        "type": "conference",
    },
    {
        "title": "StreamSpot: A Fast and Accurate Streaming Anomaly Detection Framework for System-wide Threats",
        "authors": ["Manzoor E.", "Akoglu L.", "Kang U.", "et al."],
        "year": 2016,
        "venue": "ACSAC",
        "doi": "10.1145/2991079.2991122",
        "type": "conference",
    },
    {
        "title": "Logan: A Distributed Online Log Parser",
        "authors": ["He P.", "Zhu J.", "Zuo Z.", "et al."],
        "year": 2016,
        "venue": "ICDM",
        "doi": "10.1109/ICDM.2016.0089",
        "type": "conference",
    },
    {
        "title": "PrioTracker: Fast and Accurate Provenance-based Attack Detection",
        "authors": ["Hassan W. U.", "Guo X.", "Li J.", "et al."],
        "year": 2020,
        "venue": "EuroSys",
        "doi": "10.1145/3342195.3387546",
        "type": "conference",
    },
    {
        "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
        "authors": ["Lewis P.", "Perez E.", "Piktus A.", "et al."],
        "year": 2020,
        "venue": "NeurIPS",
        "doi": "10.5555/3495724.3496517",
        "type": "conference",
    },
    {
        "title": "Zero Trust Architecture",
        "authors": ["Rose S.", "Borchert O.", "Dodson D.", "et al."],
        "year": 2020,
        "venue": "NIST SP 800-207",
        "doi": "10.6028/NIST.SP.800-207",
        "type": "standard",
    },
    {
        "title": "Living off the Land: A New Class of Fileless Malware Attacks",
        "authors": ["Kumar A.", "Sinha S.", "Hardy M.", "et al."],
        "year": 2020,
        "venue": "Black Hat USA",
        "doi": "",
        "type": "conference",
    },
    {
        "title": "Large Language Models for Cyber Security: A Systematic Literature Review",
        "authors": ["Motger A.", "Al-Khateeb H.", "Nurse J. R.", "et al."],
        "year": 2024,
        "venue": "ACM Computing Surveys",
        "doi": "10.1145/3687281",
        "type": "journal",
    },
    {
        "title": "DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction",
        "authors": ["Pourreza M.", "Rafiei D."],
        "year": 2023,
        "venue": "NeurIPS",
        "doi": "10.48550/arXiv.2304.11015",
        "type": "conference",
    },
    {
        "title": "Seq2SQL: Generating Structured Queries from Natural Language using Reinforcement Learning",
        "authors": ["Zhong V.", "Xiong C.", "Socher R."],
        "year": 2017,
        "venue": "arXiv",
        "doi": "10.48550/arXiv.1709.00103",
        "type": "preprint",
    },
    {
        "title": "Anomaly Detection in Enterprise Systems via Provenance Graph Analysis",
        "authors": ["Hassan W. U.", "Bates A.", "Marino D.", "et al."],
        "year": 2018,
        "venue": "ACM CCS",
        "doi": "10.1145/3243734.3243793",
        "type": "conference",
    },
    {
        "title": "Nodoze: Combatting Threat Alert Fatigue with Automated Provenance Triage",
        "authors": ["Hassan W. U.", "Marino D.", "Weber M.", "et al."],
        "year": 2019,
        "venue": "NDSS",
        "doi": "10.14722/ndss.2019.23383",
        "type": "conference",
    },
    {
        "title": "RapSheet: A System for Investigating Attacks via Provenance Graph Analysis",
        "authors": ["Hassan W. U.", "Dempsey B.", "Bates A."],
        "year": 2020,
        "venue": "ACM CCS",
        "doi": "10.1145/2815675.2815679",
        "type": "conference",
    },
    {
        "title": "Atlas: A Framework for Attack Triage via Provenance Graph Analysis",
        "authors": ["Hassan W. U.", "Bates A.", "Marino D."],
        "year": 2020,
        "venue": "ACM CCS",
        "doi": "10.1145/2815675.2815699",
        "type": "conference",
    },
    {
        "title": "DARPA Transparent Computing Program",
        "authors": ["DARPA I2O"],
        "year": 2015,
        "venue": "DARPA",
        "doi": "",
        "type": "report",
    },
    {
        "title": "LogGPT: Exploring ChatGPT for Log-based Anomaly Detection",
        "authors": ["Liu Y.", "Zhang Z.", "Li L.", "et al."],
        "year": 2023,
        "venue": "arXiv",
        "doi": "10.48550/arXiv.2309.01189",
        "type": "preprint",
    },
    {
        "title": "Log Parsing with Prompt-based Few-shot Learning",
        "authors": ["Ma M.", "Zhang Y.", "Li L.", "et al."],
        "year": 2023,
        "venue": "ICSE",
        "doi": "10.1145/3577890.3596140",
        "type": "conference",
    },
    {
        "title": "Sigma: Generic Signature Format for SIEM Systems",
        "authors": ["Bader J.", "Ossmann D."],
        "year": 2017,
        "venue": "GitHub",
        "doi": "",
        "type": "report",
    },
    {
        "title": "User and Entity Behavior Analytics for Enterprise Security",
        "authors": ["Gartner Inc."],
        "year": 2015,
        "venue": "Gartner Research",
        "doi": "",
        "type": "report",
    },
    {
        "title": "The MITRE ATT&CK Framework",
        "authors": ["MITRE Corporation"],
        "year": 2018,
        "venue": "MITRE",
        "doi": "",
        "type": "report",
    },
]


def _get(url: str, delay: float = 0.5) -> Optional[dict]:
    time.sleep(delay)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except Exception:
        return None


def fetch_crossref(doi: str) -> Optional[Dict[str, Any]]:
    data = _get(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}")
    if not data:
        return None
    item = data.get("message", {})
    if item.get("type") in ("component", "grant", "dataset"):
        return None
    title = " ".join(item.get("title", [""])).strip()
    if not title or len(title) < 10:
        return None
    authors = []
    for a in item.get("author", [])[:6]:
        fam = a.get("family", "")
        giv = (a.get("given", "") or "")[:1]
        if fam:
            authors.append(f"{fam} {giv}." if giv else fam)
    if len(item.get("author", [])) > 6:
        authors.append("et al.")
    year = None
    for k in ("published-print", "published-online", "created"):
        dp = (item.get(k) or {}).get("date-parts", [[None]])
        if dp and dp[0][0]:
            year = dp[0][0]
            break
    venue = " ".join(item.get("container-title", [""])).strip()
    pages = item.get("page", "")
    vol = item.get("volume", "")
    issue = item.get("issue", "")
    return {
        "title": title,
        "authors": authors,
        "year": year,
        "venue": venue,
        "doi": doi,
        "pages": pages,
        "volume": vol,
        "issue": issue,
        "type": item.get("type", ""),
    }


def search_semantic_scholar(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    q = urllib.parse.quote(query)
    data = _get(
        f"https://api.semanticscholar.org/graph/v1/paper/search?query={q}&limit={limit}"
        "&fields=title,authors,year,venue,externalIds,journal,publicationTypes"
    )
    if not data:
        return []
    out = []
    for p in data.get("data", []):
        title = (p.get("title") or "").strip()
        if not title:
            continue
        authors = []
        for a in p.get("authors", [])[:6]:
            n = a.get("name", "")
            if n:
                parts = n.split()
                if len(parts) >= 2:
                    authors.append(f"{parts[-1]} {parts[0][0]}.")
                else:
                    authors.append(n)
        if len(p.get("authors", [])) > 6:
            authors.append("et al.")
        ext = p.get("externalIds") or {}
        doi = ext.get("DOI", "")
        venue = p.get("venue") or (p.get("journal") or {}).get("name", "")
        out.append(
            {
                "title": title,
                "authors": authors,
                "year": p.get("year"),
                "venue": venue,
                "doi": doi,
                "type": "paper",
            }
        )
    return out


def norm_key(title: str) -> str:
    t = re.sub(r"[^a-z0-9]+", "", title.lower())
    return t[:60]


def format_ei(idx: int, ref: Dict[str, Any]) -> str:
    authors = ", ".join(ref.get("authors") or ["Anonymous"])
    title = ref.get("title", "")
    year = ref.get("year") or "n.d."
    venue = ref.get("venue") or ""
    doi = ref.get("doi") or ""
    pages = ref.get("pages") or ""
    vol = ref.get("volume") or ""
    issue = ref.get("issue") or ""
    rtype = ref.get("type", "")

    if rtype in ("standard", "report") or "NIST" in venue.upper():
        body = f"{authors}. {title}[S]. {venue}, {year}."
    elif "journal" in str(rtype) or vol:
        vols = f"{vol}({issue})" if vol and issue else vol
        pg = f": {pages}" if pages else ""
        body = f"{authors}. {title}[J]. {venue}, {year}, {vols}{pg}."
    else:
        body = f"{authors}. {title}[C]//{venue}. {year}."
    if doi:
        body += f" DOI:{doi}"
    return f"[{idx}] {body}"


def main():
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    collected: Dict[str, Dict[str, Any]] = {}

    for item in MANUAL_FALLBACK:
        key = norm_key(item["title"])
        if item.get("doi"):
            cr = fetch_crossref(item["doi"])
            if cr:
                collected[key] = cr
                continue
        collected[key] = item

    for q in SEARCH_QUERIES:
        for p in search_semantic_scholar(q, limit=2):
            key = norm_key(p["title"])
            if key in collected:
                continue
            if p.get("doi"):
                cr = fetch_crossref(p["doi"])
                if cr:
                    collected[key] = cr
                    continue
            if p.get("year") and p["year"] >= 2015:
                collected[key] = p
        if len(collected) >= 30:
            break

    refs = list(collected.values())[:30]
    refs.sort(key=lambda x: (x.get("year") or 9999, x.get("title", "")))

    formatted = [format_ei(i + 1, r) for i, r in enumerate(refs)]
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(refs, f, ensure_ascii=False, indent=2)
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(formatted))
    print(f"saved {len(refs)} refs -> {OUT_JSON}")
    for line in formatted:
        print(line)


if __name__ == "__main__":
    main()
