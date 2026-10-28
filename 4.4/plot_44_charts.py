import os

import matplotlib.pyplot as plt
import pandas as pd

_ROOT = os.path.dirname(os.path.abspath(__file__))


def main():
    p = os.path.join(_ROOT, "results_441_rag_prf_summary.csv")
    if not os.path.isfile(p):
        print("missing", p)
        return
    df = pd.read_csv(p)
    x = ("Precision", "Recall", "F1")
    w = 0.35
    idx = range(len(x))
    fig, ax = plt.subplots(figsize=(6, 4))
    for i, row in df.iterrows():
        off = (i - 0.5) * w
        vals = [row["Precision"], row["Recall"], row["F1"]]
        ax.bar([j + off for j in idx], vals, width=w, label=row["Mode"])
    ax.set_xticks(list(idx))
    ax.set_xticklabels(x)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.legend()
    ax.set_title("4.4.1 RAG ablation (20 campaigns, rho=3000)")
    out = os.path.join(_ROOT, "fig_441_rag_prf_bar.png")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print("saved", out)

    p2 = os.path.join(_ROOT, "results_441_stress_rag_prf_summary.csv")
    if os.path.isfile(p2):
        df2 = pd.read_csv(p2)
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        for i, row in df2.iterrows():
            off2 = (i - 0.5) * w
            vals2 = [row["Precision"], row["Recall"], row["F1"]]
            ax2.bar([j + off2 for j in idx], vals2, width=w, label=row["Mode"])
        ax2.set_xticks(list(idx))
        ax2.set_xticklabels(x)
        ax2.set_ylim(0, 1.05)
        ax2.set_ylabel("Score")
        ax2.legend()
        ax2.set_title("4.4.1 RAG ablation — stress C_21–C_25 (rho=3000)")
        out2 = os.path.join(_ROOT, "fig_441_stress_rag_prf_bar.png")
        fig2.tight_layout()
        fig2.savefig(out2, dpi=150)
        print("saved", out2)


if __name__ == "__main__":
    main()
