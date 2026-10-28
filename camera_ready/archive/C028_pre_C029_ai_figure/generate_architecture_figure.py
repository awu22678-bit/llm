"""Generate the grayscale-safe LLM-Trace architecture figure."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "llncs_submit" / "figures" / "image1.png"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
fig, ax = plt.subplots(figsize=(10.2, 4.8), dpi=300)
ax.set_xlim(0, 10.2)
ax.set_ylim(0, 4.8)
ax.axis("off")


def panel(x, y, w, h, title, lines, fill, linestyle="-"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.04,rounding_size=0.08",
        facecolor=fill, edgecolor="#202020", linewidth=1.25,
        linestyle=linestyle,
    )
    ax.add_patch(box)
    ax.text(x + 0.16, y + h - 0.28, title, fontsize=10.5, fontweight="bold", va="top")
    ax.text(x + 0.18, y + h - 0.70, "\n".join(lines), fontsize=8.6, va="top", linespacing=1.35)


def arrow(x1, y1, x2, y2, label=None, style="-"):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13,
        linewidth=1.35, color="#303030", linestyle=style,
        connectionstyle="arc3,rad=0.0",
    )
    ax.add_patch(arr)
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.13, label,
                fontsize=7.8, ha="center", va="bottom", color="#303030")

panel(0.25, 2.75, 2.05, 1.45, "1  Intent & policy context", [
    "Analyst question", "Keyword Top-1 / bigram fallback", "Untrusted policy context"
], "#FFFFFF")
panel(2.85, 2.75, 2.05, 1.45, "2  Text-to-SPL front end", [
    "Schema-constrained generation", "Syntax and repository checks", "First-attempt diagnostic"
], "#EDEDED")
panel(5.45, 2.75, 2.05, 1.45, "3  Candidate graph input", [
    "Preconstructed dependency graph", "Fixed alert", "Oracle-supplied chain start"
], "#FFFFFF", "--")
panel(8.05, 2.75, 1.90, 1.45, "4  Path ranking", [
    "Reverse closure and filtering", "Frozen binary judgments", "Deterministic top-1 path"
], "#EDEDED")

arrow(2.32, 3.47, 2.82, 3.47)
arrow(4.92, 3.47, 5.42, 3.47, "query / logs")
arrow(7.52, 3.47, 8.02, 3.47)

ax.plot([5.30, 10.05], [2.48, 2.48], color="#555555", linewidth=1.0, linestyle="--")
ax.text(7.68, 2.26, "EVALUATED PATH-RANKING SCOPE", fontsize=8.4,
        fontweight="bold", ha="center", color="#303030")
ax.text(7.68, 1.76,
        "The primary experiment begins with a preconstructed graph and an oracle chain start.\n"
        "Graph construction, start inference, enterprise generalization, and analyst benefit are not evaluated.",
        fontsize=8.4, ha="center", va="top", linespacing=1.35)

ax.text(0.27, 0.55,
        "Solid gray fills distinguish stages in grayscale; the dashed graph-input panel marks an assumed input boundary.",
        fontsize=7.6, color="#404040", va="bottom")

fig.tight_layout(pad=0.25)
fig.savefig(OUTPUT, dpi=300, bbox_inches="tight", facecolor="white")
print(f"Wrote {OUTPUT}")
