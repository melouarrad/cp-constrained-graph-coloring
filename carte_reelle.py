"""Carte du réseau TCL réel (tracés officiels), coloriée par le solveur.

    python carte_reelle.py
    python carte_reelle.py donnees/tcl_jour.json -o cartes/carte_jour.png
"""
import argparse
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import random
import textwrap

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle

from arrets_vers_json import TRACES, features
from graph_loader import load_instance
from model_cp_sat import check_coloring, solve
from teintes import COLORS_18, gap, lab

CENTRE = (4.795, 4.915, 45.715, 45.800)  # lon min, lon max, lat min, lat max
RATIO = 1.43  # un degré de latitude / un degré de longitude, à Lyon
EPAISSEUR = {"BUS": 0.9, "FUN": 3, "TRA": 3, "MET": 5}
PLAN = {"BUS": 2, "TRA": 4, "FUN": 5, "MET": 6}


def choisir_teintes(inst, colors, essais=20):
    """Teinte de chaque ligne, sans changer les classes du solveur.

    palette.assign_hues (CP-SAT) ne trouve rien à temps avec 18 couleurs : ici,
    recherche locale par échanges. Pénalité : paires de classes voisines aux
    teintes proches, les lignes fortes comptant davantage. Bon résultat, sans
    garantie d'optimalité.
    """
    hexes = list(COLORS_18.values())
    n, k = len(hexes), len(set(colors))
    if k > n:
        raise ValueError(f"Palette limitée à {n} couleurs")
    rang = {c: r for r, c in enumerate(sorted(set(colors)))}
    poids = [[0] * n for _ in range(n)]  # rangs >= k : teintes inutilisées
    fort = [mode != "BUS" for mode in inst["node_modes"]]
    for i, j in inst["edges"]:
        a, b = rang[colors[i]], rang[colors[j]]
        if a != b:
            p = {0: 1, 1: 5, 2: 50}[fort[i] + fort[j]]
            poids[a][b] += p
            poids[b][a] += p
    cout = [[0 if a == b else 1 / gap(a, b) ** 2 for b in hexes] for a in hexes]

    def total(perm):
        return sum(poids[a][b] * cout[perm[a]][perm[b]]
                   for a, b in combinations(range(n), 2))

    rng = random.Random(0)
    meilleur = None
    for _ in range(essais):
        perm = rng.sample(range(n), n)
        valeur, ameliore = total(perm), True
        while ameliore:
            ameliore = False
            for a, b in combinations(range(n), 2):
                perm[a], perm[b] = perm[b], perm[a]
                nouvelle = total(perm)
                if nouvelle < valeur - 1e-12:
                    valeur, ameliore = nouvelle, True
                else:
                    perm[a], perm[b] = perm[b], perm[a]
        if meilleur is None or valeur < meilleur[0]:
            meilleur = (valeur, perm)
    return [hexes[meilleur[1][rang[c]]] for c in colors]


def lire_traces(noms):
    """Dictionnaire ligne -> liste de polylignes (lon, lat)."""
    traces = defaultdict(list)
    for path in TRACES.values():
        for f in features(path):
            p = f["properties"]
            if p["ligne"] in noms and p["nom_type_ligne"] == "Régulière":
                traces[p["ligne"]] += [[q[:2] for q in morceau] for morceau
                                       in f["geometry"]["coordinates"]]
    return traces


def dessiner(ax, inst, traces, teinte, cadre, zoom=1.0):
    x0, x1, y0, y1 = cadre
    for nom, mode in zip(inst["node_names"], inst["node_modes"]):
        largeur, plan = EPAISSEUR[mode] * zoom, PLAN[mode]
        if mode != "BUS":  # liseré blanc : détache les lignes fortes des bus
            ax.add_collection(LineCollection(traces[nom], colors="white",
                                             lw=largeur + 2.5, zorder=plan - .5))
        ax.add_collection(LineCollection(traces[nom], colors=teinte[nom],
                                         lw=largeur, zorder=plan,
                                         capstyle="round"))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect(RATIO)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[:].set_color("#c2c2c2")


def etiqueter(ax, inst, traces, teinte, cadre):
    """Nom des lignes fortes, au point du tracé le plus loin des autres noms."""
    x0, x1, y0, y1 = cadre
    mx, my = (x1 - x0) * .04, (y1 - y0) * .04
    places = []
    for nom, mode in zip(inst["node_names"], inst["node_modes"]):
        if mode == "BUS":
            continue
        points = [p for t in traces[nom] for p in t
                  if x0 + mx < p[0] < x1 - mx and y0 + my < p[1] < y1 - my]
        if not points:
            continue
        x, y = max(points, key=lambda p: min(
            ((p[0] - a) ** 2 + (RATIO * (p[1] - b)) ** 2 for a, b in places),
            default=0))
        places.append((x, y))
        ax.text(x, y, nom, ha="center", va="center", zorder=9, fontsize=11,
                fontweight="bold",
                color="black" if lab(teinte[nom])[0] > 65 else "white",
                bbox=dict(boxstyle="round,pad=0.25", fc=teinte[nom], ec="white"))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("instance", nargs="?", default="donnees/tcl_complet.json")
    parser.add_argument("-o", "--sortie", default="cartes/carte_reelle.png")
    parser.add_argument("--temps", type=float, default=30)
    args = parser.parse_args()

    inst = load_instance(args.instance)
    noms = inst["node_names"]
    traces = lire_traces(set(noms))
    absents = [n for n in noms if not traces[n]]
    if absents:
        print("Lignes sans tracé, non dessinées :", ", ".join(absents))
    res = solve(inst, time_limit=args.temps)
    if res["colors"] is None:
        raise SystemExit(f"Pas de solution ({res['status']})")
    if check_coloring(inst, res["colors"]):
        raise SystemExit("Coloration invalide")
    hues = choisir_teintes(inst, res["colors"])
    teinte = dict(zip(noms, hues))

    points = [p for ts in traces.values() for t in ts for p in t]
    lons, lats = zip(*points)
    entier = (min(lons) - .01, max(lons) + .01, min(lats) - .01, max(lats) + .01)

    fig = plt.figure(figsize=(20, 15))
    grille = fig.add_gridspec(2, 2, height_ratios=[3.1, 1], hspace=.09, wspace=.03,
                              left=.02, right=.98, top=.91, bottom=.02)
    gauche, droite = fig.add_subplot(grille[0, 0]), fig.add_subplot(grille[0, 1])
    dessiner(gauche, inst, traces, teinte, entier)
    gauche.set_title("Réseau entier (cadre : zone agrandie)", loc="left", fontsize=13)
    x0, x1, y0, y1 = CENTRE
    gauche.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                               ec="black", lw=1.5, zorder=8))
    dessiner(droite, inst, traces, teinte, CENTRE, zoom=1.6)
    etiqueter(droite, inst, traces, teinte, CENTRE)
    droite.set_title("Centre (métro, funiculaire et tram en traits épais)",
                     loc="left", fontsize=13)

    # Une case par couleur : pastille et lignes concernées.
    groupes = defaultdict(list)
    for nom in noms:
        groupes[teinte[nom]].append(nom)
    table = fig.add_subplot(grille[1, :])
    table.axis("off")
    table.set_xlim(0, 3)
    table.set_ylim(6, 0)
    for k, (h, lignes) in enumerate(sorted(groupes.items(),
                                           key=lambda kv: noms.index(kv[1][0]))):
        col, rang = divmod(k, 6)
        table.add_patch(Rectangle((col + .01, rang + .2), .05, .55, color=h))
        table.text(col + .075, rang + .475, textwrap.fill(", ".join(lignes), 72),
                   va="center", fontsize=10.5, color="#191919")

    fig.suptitle(f"Réseau TCL : {len(noms)} lignes, {res['n_colors']} couleurs"
                 + (" (minimum prouvé)" if res["status"] == "OPTIMAL" else ""),
                 x=.02, y=.965, ha="left", fontsize=20)
    Path(args.sortie).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.sortie, dpi=130, facecolor="white")
    print("Image enregistrée :", args.sortie)


if __name__ == "__main__":
    main()
