"""Dessine la coloration trouvée et l'enregistre en PNG.

    python visualiser.py            # coloration propre
    python visualiser.py --k 5      # variante 2 (conflits en rouge)
"""
import argparse

import matplotlib.pyplot as plt
import networkx as nx

from graph_loader import load_instance
from model_cp_sat import check_coloring, solve
from palette import assign_hues
from teintes import lab

parser = argparse.ArgumentParser()
parser.add_argument("instance", nargs="?", default="tcl_jouet.json")
parser.add_argument("--k", type=int)
parser.add_argument("--distance2", action="store_true")
args = parser.parse_args()

inst = load_instance(args.instance)
res = solve(inst, K=args.k, distance2=args.distance2)
if res["colors"] is None:
    raise SystemExit(f"Pas de solution ({res['status']})")

graph = nx.Graph()
graph.add_nodes_from(range(inst["n_nodes"]))
graph.add_edges_from(inst["edges"])
names = inst.get("node_names", range(inst["n_nodes"]))
pos = nx.circular_layout(graph)
hues, _ = assign_hues(inst, res["colors"])
conflicts = check_coloring(inst, res["colors"])

plt.figure(figsize=(9, 9))
nx.draw_networkx_edges(graph, pos, edge_color="#bbbbbb")
nx.draw_networkx_edges(graph, pos, edgelist=conflicts, edge_color="red", width=4)
nx.draw_networkx_nodes(graph, pos, node_size=1100, edgecolors="black",
                       node_color=hues)
for v in graph:
    plt.text(*pos[v], names[v], ha="center", va="center", fontweight="bold",
             color="black" if lab(hues[v])[0] > 65 else "white")
plt.title(f"{res['n_colors']} couleurs, {len(conflicts)} conflit(s)")
plt.axis("off")

suffix = (f"_k{args.k}" if args.k else "") + ("_distance2" if args.distance2 else "")
output = f"coloration{suffix}.png"
plt.savefig(output, dpi=150, bbox_inches="tight")
print("Image enregistrée :", output)
