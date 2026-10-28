"""Generate the publication-ready LLM-Trace workflow figure.

The layout is sized at the LLNCS print width so font sizes remain honest after
LaTeX inclusion. The PDF is the authoritative vector artifact; PNG and SVG
copies are retained for inspection and editing.
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as MplPath


ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "llncs_submit" / "figures"
DESIGN_DIR = ROOT / "camera_ready" / "figure_design" / "C029"
OUTPUTS = (
    FIG_DIR / "image1.pdf",
    FIG_DIR / "image1.png",
    DESIGN_DIR / "figure1_ai_paper_style.pdf",
    DESIGN_DIR / "figure1_ai_paper_style.png",
    DESIGN_DIR / "figure1_ai_paper_style.svg",
)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 7.0,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "llm-trace-c029",
    }
)

# Exact LLNCS-width canvas: no later down-scaling that would make labels tiny.
fig, ax = plt.subplots(figsize=(4.80, 2.34), dpi=300)
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
ax.set_xlim(0, 100)
ax.set_ylim(0, 49)
ax.axis("off")

INK = "#172033"
MUTED = "#5F6B7A"
PALE = "#FBFCFE"
GRAY_HEAD = "#EEF2F6"
GRAY_CHIP = "#E8EDF2"
TEAL = "#148A80"
TEAL_HEAD = "#DDF3EE"
TEAL_FILL = "#F4FBF9"
CORAL = "#E45756"
CORAL_HEAD = "#FBE3E1"
CORAL_FILL = "#FFF7F6"
START = "#1D4E89"
NODE = "#CBD2D9"
EDGE = "#7E8791"

PANEL_X = (0.6, 25.2, 49.8, 74.4)
PANEL_W = 23.0
PANEL_Y = 2.5
PANEL_H = 40.6
HEADER_H = 5.3


def rounded_box(x, y, w, h, face, edge, lw=0.8, radius=1.3, z=1):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={radius}",
        facecolor=face,
        edgecolor=edge,
        linewidth=lw,
        zorder=z,
    )
    ax.add_patch(patch)
    return patch


def stage_panel(x, number, title, face, head, edge, number_fill):
    rounded_box(x, PANEL_Y, PANEL_W, PANEL_H, face, edge, lw=0.85, radius=1.4)
    rounded_box(
        x + 0.05,
        PANEL_Y + PANEL_H - HEADER_H,
        PANEL_W - 0.10,
        HEADER_H,
        head,
        "none",
        radius=1.2,
        z=2,
    )
    ax.add_patch(
        Circle(
            (x + 3.1, PANEL_Y + PANEL_H - HEADER_H / 2),
            1.75,
            facecolor=number_fill,
            edgecolor="none",
            zorder=3,
        )
    )
    ax.text(
        x + 3.1,
        PANEL_Y + PANEL_H - HEADER_H / 2,
        str(number),
        ha="center",
        va="center",
        color="white",
        fontsize=8.3,
        fontweight="bold",
        zorder=4,
    )
    ax.text(
        x + 5.5,
        PANEL_Y + PANEL_H - HEADER_H / 2,
        title,
        ha="left",
        va="center",
        color=INK,
        fontsize=7.25,
        fontweight="bold",
        linespacing=1.0,
        zorder=4,
    )


def role_chip(x, label, face, color):
    rounded_box(x + 1.1, 3.45, PANEL_W - 2.2, 4.10, face, "none", radius=0.9, z=3)
    ax.text(
        x + PANEL_W / 2,
        5.50,
        label,
        ha="center",
        va="center",
        fontsize=7.0,
        fontweight="bold",
        color=color,
        linespacing=0.92,
        zorder=4,
    )


def flow_arrow(x1, x2, y=25.2):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y),
            (x2, y),
            arrowstyle="-|>",
            mutation_scale=8.5,
            linewidth=1.05,
            color=INK,
            shrinkA=0,
            shrinkB=0,
            zorder=9,
        )
    )


def bullet(x, y, text, color=MUTED, marker="dot"):
    if marker == "ring":
        ax.add_patch(Circle((x, y), 0.65, facecolor="white", edgecolor=color, linewidth=1.15, zorder=5))
    elif marker == "line":
        ax.plot([x - 0.65, x + 0.65], [y, y], color=color, linewidth=2.0, zorder=5)
        ax.add_patch(Circle((x - 0.62, y), 0.34, facecolor="white", edgecolor=color, linewidth=1.0, zorder=6))
        ax.add_patch(Circle((x + 0.62, y), 0.34, facecolor="white", edgecolor=color, linewidth=1.0, zorder=6))
    else:
        ax.add_patch(Circle((x, y), 0.38, facecolor=color, edgecolor="none", zorder=5))
    ax.text(x + 1.5, y, text, ha="left", va="center", fontsize=7.0, color=INK, linespacing=1.12, zorder=5)


def analyst_icon(cx, cy):
    # User silhouette plus question bubble, drawn as original line art.
    ax.add_patch(Circle((cx - 1.2, cy + 1.0), 1.25, facecolor="none", edgecolor=START, linewidth=1.25, zorder=5))
    arc = MplPath(
        [(cx - 3.2, cy - 2.2), (cx - 2.6, cy - 0.4), (cx + 0.2, cy - 0.4), (cx + 0.8, cy - 2.2)],
        [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4],
    )
    ax.add_patch(PathPatch(arc, fill=False, edgecolor=START, linewidth=1.25, zorder=5))
    rounded_box(cx + 0.3, cy - 0.2, 4.0, 2.8, "white", START, lw=1.05, radius=0.55, z=5)
    ax.text(cx + 2.3, cy + 1.2, "?", ha="center", va="center", color=START, fontsize=8.4, fontweight="bold", zorder=6)
    ax.add_patch(
        Polygon(
            [(cx + 1.0, cy - 0.2), (cx + 1.45, cy - 1.0), (cx + 2.0, cy - 0.2)],
            closed=True,
            facecolor="white",
            edgecolor=START,
            linewidth=0.9,
            zorder=5,
        )
    )


def spl_icon(cx, cy):
    # Document outline with an SPL motif.
    verts = [
        (cx - 3.0, cy - 2.8),
        (cx - 3.0, cy + 3.0),
        (cx + 1.2, cy + 3.0),
        (cx + 3.0, cy + 1.2),
        (cx + 3.0, cy - 2.8),
        (cx - 3.0, cy - 2.8),
    ]
    ax.plot([p[0] for p in verts], [p[1] for p in verts], color=START, linewidth=1.2, zorder=5)
    ax.plot([cx + 1.2, cx + 1.2, cx + 3.0], [cy + 3.0, cy + 1.2, cy + 1.2], color=START, linewidth=1.0, zorder=5)
    ax.text(cx, cy + 0.4, "SPL", ha="center", va="center", fontsize=7.5, fontweight="bold", color=START, zorder=6)
    ax.plot([cx - 1.7, cx + 1.4], [cy - 1.2, cy - 1.2], color=START, linewidth=0.9, zorder=5)


def graph_icon(x, y, w, h, highlight=False):
    # Shared topology visually binds the fixed candidate input to ranked output.
    pts = {
        "s": (x + 0.08 * w, y + 0.34 * h),
        "a": (x + 0.92 * w, y + 0.67 * h),
        "n1": (x + 0.25 * w, y + 0.20 * h),
        "n2": (x + 0.29 * w, y + 0.54 * h),
        "n3": (x + 0.47 * w, y + 0.77 * h),
        "n4": (x + 0.53 * w, y + 0.39 * h),
        "n5": (x + 0.73 * w, y + 0.20 * h),
        "n6": (x + 0.76 * w, y + 0.48 * h),
        "n7": (x + 0.58 * w, y + 0.94 * h),
        "n8": (x + 0.14 * w, y + 0.82 * h),
    }
    edges = [
        ("s", "n1"),
        ("s", "n2"),
        ("n1", "n4"),
        ("n2", "n3"),
        ("n2", "n4"),
        ("n3", "n7"),
        ("n7", "a"),
        ("n4", "n6"),
        ("n6", "a"),
        ("n4", "n5"),
        ("n5", "n6"),
        ("n8", "n2"),
        ("n8", "n3"),
        ("n3", "n6"),
    ]
    path_edges = {("s", "n2"), ("n2", "n3"), ("n3", "n7"), ("n7", "a")}
    for u, v in edges:
        active = highlight and (u, v) in path_edges
        color = CORAL if active else EDGE
        alpha = 1.0 if active or not highlight else 0.28
        ax.add_patch(
            FancyArrowPatch(
                pts[u],
                pts[v],
                arrowstyle="-|>",
                mutation_scale=4.2,
                linewidth=1.35 if active else 0.58,
                color=color,
                alpha=alpha,
                shrinkA=2.4,
                shrinkB=2.8,
                zorder=4 if active else 2,
            )
        )
    path_nodes = {"s", "n2", "n3", "n7", "a"}
    for name, (nx, ny) in pts.items():
        if name == "s":
            edge, fill, radius, lw = START, "white", 1.05, 1.35
        elif name == "a":
            edge, fill, radius, lw = CORAL, "white", 1.05, 1.35
        elif highlight and name in path_nodes:
            edge, fill, radius, lw = CORAL, CORAL_HEAD, 0.80, 1.05
        else:
            edge, fill, radius, lw = EDGE, NODE, 0.68, 0.65
        alpha = 1.0 if not highlight or name in path_nodes else 0.38
        ax.add_patch(Circle((nx, ny), radius, facecolor=fill, edgecolor=edge, linewidth=lw, alpha=alpha, zorder=6))


# Stages 1--2 recede; stage 3 is fixed input; stage 4 is the evaluated mechanism.
stage_panel(PANEL_X[0], 1, "Intent & policy\ncontext", PALE, GRAY_HEAD, "#AEB9C5", "#697684")
stage_panel(PANEL_X[1], 2, "Text-to-SPL\nfront end", PALE, GRAY_HEAD, "#AEB9C5", "#697684")
stage_panel(PANEL_X[2], 3, "Candidate graph\ninput", TEAL_FILL, TEAL_HEAD, TEAL, TEAL)
stage_panel(PANEL_X[3], 4, "Path ranking", CORAL_FILL, CORAL_HEAD, CORAL, CORAL)

# The vertical dash is the graph-input boundary. The top bracket groups the
# ranking experiment without claiming graph construction/start inference.
ax.plot([49.0, 49.0], [1.9, 45.2], color=START, linewidth=0.95, linestyle=(0, (3.0, 2.2)), zorder=8)
ax.plot([49.0, 98.0], [45.2, 45.2], color=START, linewidth=0.95, linestyle=(0, (3.0, 2.2)), zorder=8)
ax.plot([98.0, 98.0], [45.2, 43.8], color=START, linewidth=0.95, linestyle=(0, (3.0, 2.2)), zorder=8)
ax.text(73.5, 47.1, "PRIMARY PATH-RANKING EXPERIMENT", ha="center", va="center", fontsize=7.35, fontweight="bold", color=START)

flow_arrow(23.7, 25.0)
flow_arrow(48.3, 49.6)
flow_arrow(72.9, 74.2)

analyst_icon(PANEL_X[0] + PANEL_W / 2 - 0.5, 31.6)
bullet(PANEL_X[0] + 2.4, 24.9, "Analyst question")
bullet(PANEL_X[0] + 2.4, 19.8, "Keyword Top-1 /\nbigram fallback")
bullet(PANEL_X[0] + 2.4, 13.2, "Untrusted policy\ncontext")
role_chip(PANEL_X[0], "FRONT-END\nCONTEXT", GRAY_CHIP, MUTED)

spl_icon(PANEL_X[1] + PANEL_W / 2, 31.6)
bullet(PANEL_X[1] + 2.4, 25.0, "Schema-\nconstrained SPL\ngeneration")
bullet(PANEL_X[1] + 2.4, 18.0, "Syntax &\nrepository checks")
bullet(PANEL_X[1] + 2.4, 11.9, "First-attempt\ndiagnostic")
role_chip(PANEL_X[1], "AUXILIARY\nDIAGNOSTIC", GRAY_CHIP, MUTED)

graph_icon(PANEL_X[2] + 2.5, 26.0, PANEL_W - 5.0, 10.2, highlight=False)
bullet(PANEL_X[2] + 2.5, 20.8, "Preconstructed\ndependency graph", color=EDGE)
bullet(PANEL_X[2] + 2.5, 16.7, "Fixed alert", color=CORAL, marker="ring")
bullet(PANEL_X[2] + 2.5, 12.6, "Oracle chain\nstart", color=START, marker="ring")
role_chip(PANEL_X[2], "FIXED INPUT", "#D5F0EA", TEAL)

graph_icon(PANEL_X[3] + 2.5, 26.0, PANEL_W - 5.0, 10.2, highlight=True)
bullet(PANEL_X[3] + 2.5, 21.8, "Reverse closure", color=CORAL)
bullet(PANEL_X[3] + 2.5, 17.7, "Label-free\nfiltering", color=CORAL)
bullet(PANEL_X[3] + 2.5, 13.4, "Frozen-score\nlookup", color=CORAL)
bullet(PANEL_X[3] + 2.5, 9.2, "Deterministic\ntop-1 path", color=CORAL, marker="line")
role_chip(PANEL_X[3], "EVALUATED", "#F8D5D2", CORAL)

FIG_DIR.mkdir(parents=True, exist_ok=True)
DESIGN_DIR.mkdir(parents=True, exist_ok=True)
for output in OUTPUTS:
    output.parent.mkdir(parents=True, exist_ok=True)
    kwargs = {"facecolor": "white"}
    suffix = output.suffix.lower()
    if suffix == ".png":
        kwargs["dpi"] = 300
        kwargs["metadata"] = {"Software": "LLM-Trace deterministic figure generator"}
    elif suffix == ".pdf":
        kwargs["metadata"] = {
            "Creator": "LLM-Trace deterministic figure generator",
            "CreationDate": None,
            "ModDate": None,
        }
    elif suffix == ".svg":
        kwargs["metadata"] = {"Creator": "LLM-Trace deterministic figure generator", "Date": None}
    fig.savefig(output, **kwargs)
    print(f"Wrote {output}")

plt.close(fig)
