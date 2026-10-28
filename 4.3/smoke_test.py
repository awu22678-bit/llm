from generate_dataset import build_provenance_graph
from run_43_exp import engine_siem, engine_watson, engine_captain

G, gt = build_provenance_graph(noise_ratio=3000)
print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
print(f"GT attack edges ({gt['n_attack_edges']}): {gt['attack_edge_set']}")

_, p, r, f1, tp, fp, fn, ms = engine_siem(G, gt)
print(f"\nSIEM    : P={p:.3f}  R={r:.3f}  F1={f1:.3f}  TP={tp} FP={fp} FN={fn}  ({ms:.0f}ms)")

_, p, r, f1, tp, fp, fn, ms = engine_watson(G, gt)
print(f"WATSON  : P={p:.4f} R={r:.3f}  F1={f1:.4f} TP={tp} FP={fp} FN={fn}  ({ms:.0f}ms)")

captain_out, p, r, f1, tp, fp, fn, ms = engine_captain(G, gt)
print(f"Captain : P={p:.4f} R={r:.3f}  F1={f1:.4f} TP={tp} FP={fp} FN={fn}  total_edges={len(captain_out)}  ({ms:.0f}ms)")
print("\nSmoke test PASSED.")
