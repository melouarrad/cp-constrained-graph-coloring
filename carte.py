"""Carte schématique du réseau TCL, coloriée par le solveur.

    python carte.py          # coloration propre
    python carte.py --k 5    # variante 2 (conflits signalés en pointillés)
"""
import argparse

import matplotlib.pyplot as plt

from graph_loader import load_instance
from model_cp_sat import check_coloring, solve
from palette import assign_hues
from teintes import lab

# Positions approximatives (latitude, longitude), saisies à la main.
S = {
 "perrache": (45.749, 4.826), "bellecour": (45.758, 4.833), "hdv": (45.767, 4.836),
 "foch": (45.769, 4.846), "charpennes": (45.771, 4.863), "gratteciel": (45.769, 4.884),
 "soie": (45.761, 4.922), "brotteaux": (45.767, 4.860), "partdieu": (45.761, 4.859),
 "guichard": (45.759, 4.848), "saxe": (45.753, 4.846), "mace": (45.745, 4.842),
 "debourg": (45.731, 4.834), "gerland": (45.727, 4.831), "oullins": (45.715, 4.808),
 "stgenis": (45.698, 4.797), "croixrousse": (45.774, 4.832), "cuire": (45.786, 4.832),
 "vaise": (45.781, 4.805), "gorge": (45.766, 4.805), "vieuxlyon": (45.760, 4.826),
 "guillotiere": (45.755, 4.842), "monplaisir": (45.746, 4.871),
 "blanche": (45.743, 4.879), "mermoz": (45.731, 4.888), "venissieux": (45.706, 4.888),
 "stjust": (45.756, 4.813), "fourviere": (45.764, 4.817), "montrochet": (45.737, 4.817),
 "doua": (45.779, 4.873), "iut": (45.787, 4.886), "jetdeau": (45.737, 4.862),
 "desgenettes": (45.738, 4.896), "bron": (45.734, 4.913), "stpriest": (45.697, 4.945),
 "gvilleurbanne": (45.757, 4.884), "decines": (45.768, 4.959), "meyzieu": (45.767, 5.005),
 "manufacture": (45.748, 4.862), "beauvisage": (45.727, 4.866),
 "feyzin": (45.687, 4.872), "eurexpo": (45.728, 4.953), "olvallee": (45.759, 4.982),
}
LINES = {
 "A": "perrache bellecour hdv foch charpennes gratteciel soie",
 "B": "charpennes brotteaux partdieu guichard saxe mace debourg gerland oullins stgenis",
 "C": "hdv croixrousse cuire",
 "D": "vaise gorge vieuxlyon bellecour guillotiere saxe monplaisir blanche mermoz venissieux",
 "F1": "vieuxlyon stjust",
 "F2": "vieuxlyon fourviere",
 "T1": "debourg montrochet perrache guillotiere partdieu charpennes doua iut",
 "T2": "montrochet perrache mace jetdeau blanche desgenettes bron stpriest",
 "T3": "partdieu gvilleurbanne soie decines meyzieu",
 "T4": "doua charpennes partdieu manufacture jetdeau beauvisage venissieux feyzin",
 "T5": "blanche desgenettes bron eurexpo",
 "T6": "debourg beauvisage mermoz desgenettes gvilleurbanne gratteciel doua",
 "T7": "soie decines olvallee",
}


parser = argparse.ArgumentParser()
parser.add_argument("--k", type=int)
parser.add_argument("--distance2", action="store_true")
parser.add_argument("--all-different", action="store_true")
parser.add_argument("--max-per-color", type=int)
parser.add_argument("--min-gap", type=float)
args = parser.parse_args()

inst = load_instance("tcl_jouet.json")
if args.max_per_color is not None:
    inst["max_per_color"] = args.max_per_color
res = solve(inst, K=args.k, distance2=args.distance2,
            all_different=args.all_different,
            capacity=args.max_per_color is not None, min_gap=args.min_gap)
if res["colors"] is None:
    raise SystemExit(f"Pas de solution ({res['status']})")
names = inst["node_names"]
if args.min_gap is None:
    hues, _ = assign_hues(inst, res["colors"])
else:
    hues = res["hues"]  # teintes imposées par la contrainte du modèle
color = dict(zip(names, hues))
conflicts = [(names[i], names[j]) for i, j in check_coloring(inst, res["colors"])]
in_conflict = {name for pair in conflicts for name in pair}

fig, ax = plt.subplots(figsize=(14, 11))
# Décalage pour que les lignes qui partagent un tronçon restent visibles.
shift = {"T1": -1, "T2": 1, "T4": 1, "T7": -1, "T5": -1}
for name, path in LINES.items():
    d = shift.get(name, 0) * 0.0009
    xs = [S[s][1] + d / 1.43 for s in path.split()]
    ys = [S[s][0] - d for s in path.split()]
    width = 7 if len(name) == 1 else 4
    ax.plot(xs, ys, color=color[name], lw=width, solid_capstyle="round",
            solid_joinstyle="round", zorder=2 if len(name) == 1 else 3)
    if name in in_conflict:
        ax.plot(xs, ys, color="black", lw=1.5, ls=":", zorder=4)

# Étiquette de chaque ligne : station d'extrémité et décalage en points.
LABELS = {"A": ("perrache", 4, -30), "B": ("stgenis", 0, 0), "C": ("cuire", 0, 0),
          "D": ("vaise", 0, 0), "F1": ("stjust", -22, -6), "F2": ("fourviere", -18, 10),
          "T1": ("iut", 0, 0), "T2": ("stpriest", 0, 0), "T3": ("meyzieu", 0, 0),
          "T4": ("feyzin", 0, 0), "T5": ("eurexpo", 0, 0), "T6": ("debourg", -4, -22),
          "T7": ("olvallee", 0, 0)}
for name, (end, dx, dy) in LABELS.items():
    ax.annotate(name, (S[end][1], S[end][0]), xytext=(dx, dy),
                textcoords="offset points", ha="center", va="center", zorder=7,
                fontsize=11, fontweight="bold", color="black" if lab(color[name])[0] > 65 else "white",
                bbox=dict(boxstyle="round,pad=0.3", fc=color[name], ec="white"))

stops = [s for path in LINES.values() for s in path.split()]
hubs = [s for s in S if stops.count(s) > 1]
ax.scatter([S[s][1] for s in hubs], [S[s][0] for s in hubs], s=55,
           color="white", edgecolors="black", zorder=5)
for s, label in [("bellecour", "Bellecour"), ("partdieu", "Part-Dieu"),
                 ("perrache", "Perrache"), ("charpennes", "Charpennes"),
                 ("blanche", "Grange Blanche"), ("soie", "La Soie")]:
    ax.annotate(label, (S[s][1], S[s][0]), xytext=(7, 7),
                textcoords="offset points", fontsize=9, zorder=6)

title = f"Réseau TCL colorié par CP-SAT : {res['n_colors']} couleurs"
if conflicts:
    title += " | conflits : " + ", ".join(f"{a}-{b}" for a, b in conflicts)
ax.set_title(title, fontsize=15)
ax.set_aspect(1.43)
ax.axis("off")

suffix = "".join([
    f"_k{args.k}" if args.k else "",
    "_distance2" if args.distance2 else "",
    "_alldiff" if args.all_different else "",
    f"_max{args.max_per_color}" if args.max_per_color else "",
    f"_ecart{args.min_gap:g}" if args.min_gap else ""])
output = f"carte{suffix}.png"
fig.savefig(output, dpi=160, bbox_inches="tight")
print("Image enregistrée :", output)
