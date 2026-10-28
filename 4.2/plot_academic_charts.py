import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'Times New Roman'
plt.rcParams['font.size'] = 14
plt.rcParams['axes.linewidth'] = 1.5
plt.rcParams['xtick.major.width'] = 1.5
plt.rcParams['ytick.major.width'] = 1.5

def plot_fig_1_esr_bar():
    labels = ['Main Set (500 Queries)', 'Stress Set (75 Queries)']
    vanilla = [14.8, 22.7]
    schema_only = [79.4, 69.3]
    llm_trace = [100.0, 98.7]

    x = np.arange(len(labels))
    width = 0.25

    fig, ax = plt.subplots(figsize=(8, 6))
    rects1 = ax.bar(x - width, vanilla, width, label='Vanilla LLM', color='#D9D9D9', edgecolor='black', hatch='//')
    rects2 = ax.bar(x, schema_only, width, label='Model + Schema', color='#5B9BD5', edgecolor='black', hatch='\\\\')
    rects3 = ax.bar(x + width, llm_trace, width, label='LLM-Trace (Ours)', color='#C00000', edgecolor='black')

    def autolabel(rects):
        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height}%',
                        xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=12, fontweight='bold')

    autolabel(rects1)
    autolabel(rects2)
    autolabel(rects3)

    ax.set_ylabel('Execution Success Rate (ESR) %', fontweight='bold', fontsize=16)
    ax.set_title('RQ1: Cross-modal Compilation Accuracy (Ablation)', fontweight='bold', fontsize=16, pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontweight='bold', fontsize=14)
    ax.set_ylim(0, 115)
    ax.legend(loc='upper left', framealpha=0.9, edgecolor='black')
    ax.grid(axis='y', linestyle='--', alpha=0.7)

    plt.tight_layout()
    plt.savefig('Fig_4_1_ESR_Comparison.png', dpi=600)
    plt.savefig('Fig_4_1_ESR_Comparison.pdf')
    print("Fig_4_1 done")

def plot_fig_2_markov_convergence():
    t_rounds = [0, 1, 2, 3]
    main_set_convergence = [91.0, 100.0, 100.0, 100.0]
    stress_set_convergence = [85.3, 94.7, 98.7, 98.7]

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(t_rounds, main_set_convergence, marker='o', markersize=10, linestyle='-', linewidth=3,
            color='#2F5597', label=r'Main Set (Avg $\Delta$Time: 2038ms)')
    ax.plot(t_rounds, stress_set_convergence, marker='s', markersize=10, linestyle='--', linewidth=3,
            color='#C00000', label=r'Stress Set (Avg $\Delta$Time: 3102ms)')

    for i, txt in enumerate(main_set_convergence[:2]):
        ax.annotate(f'{txt}%', (t_rounds[i], main_set_convergence[i]),
                    textcoords="offset points", xytext=(-15, 10), ha='center', fontsize=12, fontweight='bold', color='#2F5597')

    for i, txt in enumerate(stress_set_convergence[:3]):
        ax.annotate(f'{txt}%', (t_rounds[i], stress_set_convergence[i]),
                    textcoords="offset points", xytext=(20, -15), ha='center', fontsize=12, fontweight='bold', color='#C00000')

    ax.set_xlabel(r'Markovian Iteration Round ($t$)', fontweight='bold', fontsize=16)
    ax.set_ylabel('Cumulative ESR (%)', fontweight='bold', fontsize=16)
    ax.set_title('RQ1: Self-Reflexion Convergence & Latency', fontweight='bold', fontsize=16, pad=15)
    ax.set_xticks(t_rounds)
    ax.set_xticklabels([r'$t=0$', r'$t=1$', r'$t=2$', r'$t=3$'], fontsize=14)
    ax.set_ylim(80, 105)
    ax.legend(loc='lower right', framealpha=0.9, edgecolor='black', fontsize=12)
    ax.grid(True, linestyle=':', alpha=0.8, color='gray')

    plt.tight_layout()
    plt.savefig('Fig_4_2_Markov_Convergence.png', dpi=600)
    plt.savefig('Fig_4_2_Markov_Convergence.pdf')
    print("Fig_4_2 done")

if __name__ == '__main__':
    plot_fig_1_esr_bar()
    plot_fig_2_markov_convergence()
