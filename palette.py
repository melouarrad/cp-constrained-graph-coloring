"""Choix des teintes : éviter la confusion visuelle entre lignes proches.

Le solveur regroupe les lignes en classes de couleur. Cette seconde étape
attribue à chaque classe une teinte réelle, sans changer les classes, en
maximisant l'écart visuel (distance CIELAB) entre lignes à distance <= 2 :
d'abord le plus petit écart, puis la somme des écarts.
"""
from itertools import combinations

from ortools.sat.python import cp_model

from model_cp_sat import distance2_pairs
from teintes import COLORS, gap

def assign_hues(inst, colors):
    """Retourne (teinte de chaque ligne, plus petit écart obtenu)."""
    hexes = list(COLORS.values())
    size = len(hexes)
    classes = sorted(set(colors))
    if len(classes) > size:
        raise ValueError(f"Palette limitée à {size} couleurs")

    weights = {}  # paires de classes proches -> nombre de paires de lignes
    for i, j in list(inst["edges"]) + distance2_pairs(inst):
        if colors[i] != colors[j]:
            key = tuple(sorted((colors[i], colors[j])))
            weights[key] = weights.get(key, 0) + 1

    model = cp_model.CpModel()
    hue = {c: model.new_int_var(0, size - 1, f"h{c}") for c in classes}
    model.add_all_different(hue.values())
    table = [int(gap(a, b)) for a in hexes for b in hexes]

    gaps, total = [], []
    for a, b in combinations(classes, 2):
        if (a, b) not in weights:
            continue
        index = model.new_int_var(0, size * size - 1, f"i{a}_{b}")
        model.add(index == size * hue[a] + hue[b])
        d = model.new_int_var(0, max(table), f"d{a}_{b}")
        model.add_element(index, table, d)
        gaps.append(d)
        total.append(weights[a, b] * d)

    if gaps:
        smallest = model.new_int_var(0, max(table), "smallest")
        model.add_min_equality(smallest, gaps)
        model.maximize(100000 * smallest + sum(total))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10
    if solver.solve(model) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError("Aucune attribution de teintes trouvée")
    result = [hexes[solver.value(hue[c])] for c in colors]
    return result, solver.value(smallest) if gaps else None
