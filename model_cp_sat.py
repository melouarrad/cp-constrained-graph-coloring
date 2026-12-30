"""Coloration sous contraintes avec CP-SAT.

Variante 1 (K = None) : coloration propre, nombre de couleurs minimal.
Variante 2 (K fixé)   : au plus K couleurs, nombre d'arêtes en conflit minimal.

Contraintes optionnelles, toujours dures : distance-2, couleurs distinctes
sur priority_subset, au plus max_per_color sommets par couleur, teintes
éloignées d'au moins min_gap entre lignes proches.
"""
import argparse
from itertools import combinations
import math
import time

from ortools.sat.python import cp_model

from graph_loader import load_instance
from teintes import COLORS, gap


def distance2_pairs(inst):
    """Paires à distance exactement 2 (voisin commun, mais pas adjacentes)."""
    neighbors = [set() for _ in range(inst["n_nodes"])]
    for i, j in inst["edges"]:
        neighbors[i].add(j)
        neighbors[j].add(i)
    pairs = set()
    for around in neighbors:
        for i in around:
            for j in around:
                if i < j and j not in neighbors[i]:
                    pairs.add((i, j))
    return sorted(pairs)


def dsatur(inst, distance2=False, all_different=False, capacity=False):
    """Coloration gloutonne valide (pas forcément optimale) : on colorie à
    chaque étape le sommet qui voit le plus de couleurs différentes."""
    n = inst["n_nodes"]
    pairs = list(inst["edges"])
    if distance2:
        pairs += distance2_pairs(inst)
    if all_different:
        pairs += combinations(set(inst["priority_subset"]), 2)
    neighbors = [set() for _ in range(n)]
    for i, j in pairs:
        neighbors[i].add(j)
        neighbors[j].add(i)
    cap = inst["max_per_color"] if capacity else n
    colors = [None] * n
    seen = [set() for _ in range(n)]  # couleurs déjà prises par les voisins
    used = [0] * n  # nombre de sommets par couleur
    todo = set(range(n))
    while todo:
        v = max(todo, key=lambda u: (len(seen[u]), len(neighbors[u]), -u))
        todo.remove(v)
        c = next(c for c in range(n) if c not in seen[v] and used[c] < cap)
        colors[v] = c
        used[c] += 1
        for u in neighbors[v]:
            seen[u].add(c)
    return colors


def find_clique(inst, distance2=False, all_different=False, max_nodes=20000):
    """Grande clique : sommets devant tous avoir des couleurs différentes. Sa
    taille est donc une borne inférieure du nombre de couleurs. C'est la plus
    grande possible si la recherche finit avant max_nodes noeuds (limite en
    noeuds et non en temps, pour que le résultat soit reproductible)."""
    n = inst["n_nodes"]
    pairs = list(inst["edges"])
    if distance2:
        pairs += distance2_pairs(inst)
    if all_different:
        pairs += combinations(set(inst["priority_subset"]), 2)
    neighbors = [set() for _ in range(n)]
    for i, j in pairs:
        neighbors[i].add(j)
        neighbors[j].add(i)
    order = sorted(range(n), key=lambda v: (-len(neighbors[v]), v))
    rank = {v: r for r, v in enumerate(order)}
    # Ensembles de sommets codés en entiers : le bit r est le sommet order[r].
    masks = [sum(1 << rank[u] for u in neighbors[v]) for v in order]
    best, nodes = [], 0

    def expand(clique, candidates):
        nonlocal best, nodes
        nodes += 1
        # Coloration gloutonne des candidats : c couleurs => au plus c sommets
        # de plus dans la clique.
        colored, c, rest = [], 0, candidates
        while rest:
            c += 1
            free = rest
            while free:
                bit = free & -free
                r = bit.bit_length() - 1
                rest ^= bit
                free = (free ^ bit) & ~masks[r]
                colored.append((r, c))
        for r, c in reversed(colored):
            if len(clique) + c <= len(best) or nodes >= max_nodes:
                return
            if candidates & masks[r]:
                expand(clique + [r], candidates & masks[r])
            elif len(clique) + 1 > len(best):
                best = clique + [r]
            candidates &= ~(1 << r)

    if n:
        expand([], (1 << n) - 1)
    return [order[r] for r in best]


def clique_conflicts(size, K):
    """Conflits inévitables dans une clique de cette taille avec K couleurs :
    le mieux est de répartir ses sommets également entre les couleurs."""
    q, extra = divmod(size, K)
    return K * q * (q - 1) // 2 + extra * q


def build_model(inst, K=None, distance2=False, all_different=False,
                capacity=False, min_gap=None, break_symmetry=True,
                use_dsatur=False, clique=None):
    """Retourne (model, color, k, hue). capacity=True applique max_per_color.
    hue (None sans min_gap) donne la teinte de chaque sommet dans COLORS.
    use_dsatur=True (variante 1, sans min_gap) part d'une coloration DSATUR :
    elle borne le nombre de couleurs et sert de solution de départ.
    clique (voir find_clique) donne une borne inférieure, et ses sommets passent
    en premier dans la cassure de symétrie, ce qui fixe leurs couleurs."""
    n = inst["n_nodes"]
    cap = inst["max_per_color"] if capacity else None
    if capacity and (cap is None or cap < 1):
        raise ValueError("capacity=True demande max_per_color >= 1")
    if K is not None and K < 1:
        raise ValueError("K doit valoir au moins 1")
    if use_dsatur and (K is not None or min_gap is not None):
        raise ValueError("DSATUR est incompatible avec K et min_gap")

    degree = [0] * n
    for i, j in inst["edges"]:
        degree[i] += 1
        degree[j] += 1
    # Ordre des sommets utilisé par la cassure de symétrie.
    in_clique = set(clique or [])
    order = sorted(range(n), key=lambda v: (v not in in_clique, -degree[v]))
    start = None
    if use_dsatur and n:
        start = dsatur(inst, distance2, all_different, capacity)
        # Renumérotation selon order, pour respecter la cassure de symétrie.
        rank = {}
        for v in order:
            rank.setdefault(start[v], len(rank))
        start = [rank[c] for c in start]

    if K is not None:
        k = K
    elif start is not None:
        k = max(start) + 1
    elif distance2 or all_different or capacity:
        k = n  # borne sûre : une couleur par sommet
    else:
        k = max(degree, default=0) + 1

    if min_gap is not None:
        k = min(k, len(COLORS))  # une teinte distincte par couleur

    model = cp_model.CpModel()
    color = [model.new_int_var(0, k - 1, f"c{v}") for v in range(n)]

    if start is not None:
        for v in range(n):
            model.add_hint(color[v], start[v])

    # Adjacence : dure en variante 1, pénalisée en variante 2.
    if K is None:
        for i, j in inst["edges"]:
            model.add(color[i] != color[j])
        objective = model.new_int_var(0, k - 1, "max_color")
        model.add_max_equality(objective, color)
        if clique:
            model.add(objective >= len(clique) - 1)
    else:
        conflicts = []
        for i, j in inst["edges"]:
            conflict = model.new_bool_var(f"conflict_{i}_{j}")
            model.add(color[i] != color[j]).only_enforce_if(conflict.Not())
            model.add(color[i] == color[j]).only_enforce_if(conflict)
            conflicts.append(conflict)
        objective = sum(conflicts)
        if clique:
            model.add(objective >= clique_conflicts(len(clique), K))
    model.minimize(objective)

    if distance2:
        for i, j in distance2_pairs(inst):
            model.add(color[i] != color[j])

    if all_different and len(inst["priority_subset"]) > 1:
        model.add_all_different([color[v] for v in set(inst["priority_subset"])])

    if cap is not None:
        # CP-SAT n'a pas de GlobalCardinality : booléens x[v][c] puis somme.
        x = [[model.new_bool_var(f"x{v}_{c}") for c in range(k)]
             for v in range(n)]
        for v in range(n):
            model.add_exactly_one(x[v])
            model.add(color[v] == sum(c * x[v][c] for c in range(k)))
        for c in range(k):
            model.add(sum(x[v][c] for v in range(n)) <= cap)

    hue = None
    if min_gap is not None:
        hexes = list(COLORS.values())
        size = len(hexes)
        # hue_of[c] : teinte attribuée à la couleur c, toutes différentes.
        hue_of = [model.new_int_var(0, size - 1, f"h{c}") for c in range(k)]
        model.add_all_different(hue_of)
        hue = [model.new_int_var(0, size - 1, f"hv{v}") for v in range(n)]
        for v in range(n):
            model.add_element(color[v], hue_of, hue[v])
        too_close = [(a, b) for a in range(size) for b in range(size)
                     if a != b and gap(hexes[a], hexes[b]) < min_gap]
        close_lines = list(inst["edges"])
        if distance2:
            close_lines += distance2_pairs(inst)
        if too_close:
            for i, j in close_lines:
                model.add_forbidden_assignments([hue[i], hue[j]], too_close)

    if break_symmetry and n:
        # Les couleurs sont interchangeables : sommet de plus haut degré en
        # couleur 0, puis une nouvelle couleur vaut au plus (max précédent + 1).
        model.add(color[order[0]] == 0)
        highest = color[order[0]]
        for pos, v in enumerate(order[1:], 1):
            model.add(color[v] <= highest + 1)
            new_highest = model.new_int_var(0, k - 1, f"m{pos}")
            model.add_max_equality(new_highest, [highest, color[v]])
            highest = new_highest

    return model, color, k, hue


def solve(inst, time_limit=30.0, params=None, use_clique=False, **options):
    """options : arguments de build_model. params : paramètres CP-SAT,
    par exemple {"num_workers": 1}. use_clique=True cherche d'abord une
    clique ; ce temps est compris dans time_limit et dans le temps rendu."""
    clique, clique_time = None, 0.0
    if use_clique:
        start = time.perf_counter()
        # En variante 2 seule l'adjacence compte : elle seule crée des conflits.
        strict = options.get("K") is None
        clique = find_clique(inst, strict and options.get("distance2", False),
                             strict and options.get("all_different", False))
        clique_time = time.perf_counter() - start
    model, color, _, hue = build_model(inst, clique=clique, **options)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max(time_limit - clique_time, 0.1)
    for name, value in (params or {}).items():
        setattr(solver.parameters, name, value)
    status = solver.solve(model)
    result = {"status": solver.status_name(status), "colors": None,
              "n_colors": None, "n_conflicts": None, "hues": None,
              "time": solver.wall_time + clique_time,
              "branches": solver.num_branches,
              "clique": len(clique) if use_clique else None}
    # Borne inférieure prouvée : nombre de couleurs (K None) ou de conflits.
    bound = math.ceil(solver.best_objective_bound - 1e-6)
    if options.get("K") is None:
        bound = max(bound, 0) + 1  # les couleurs partent de 0
    result["bound"] = bound
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        colors = [solver.value(c) for c in color]
        result.update(colors=colors, n_colors=len(set(colors)),
                      n_conflicts=len(check_coloring(inst, colors)))
        if hue is not None:
            hexes = list(COLORS.values())
            result["hues"] = [hexes[solver.value(h)] for h in hue]
    return result


def check_coloring(inst, colors):
    """Vérification indépendante du solveur : liste des arêtes en conflit."""
    if len(colors) != inst["n_nodes"]:
        raise ValueError("Il faut exactement une couleur par sommet")
    return [(i, j) for i, j in inst["edges"] if colors[i] == colors[j]]


def check_options(inst, colors, K=None, distance2=False, all_different=False,
                  capacity=False, min_gap=None, hues=None):
    """Liste des violations des contraintes dures (hors adjacence)."""
    errors = []
    if K is not None and len(set(colors)) > K:
        errors.append(f"plus de {K} couleurs")
    if distance2:
        errors += [f"distance-2 : {i}, {j}" for i, j in distance2_pairs(inst)
                   if colors[i] == colors[j]]
    if all_different:
        subset = set(inst["priority_subset"])
        if len({colors[v] for v in subset}) < len(subset):
            errors.append("priority_subset : couleur répétée")
    if capacity:
        errors += [f"couleur {c} trop utilisée" for c in set(colors)
                   if colors.count(c) > inst["max_per_color"]]
    if min_gap is not None and hues is not None:
        close = list(inst["edges"]) + (distance2_pairs(inst) if distance2 else [])
        errors += [f"teintes trop proches : {i}, {j}" for i, j in close
                   if colors[i] != colors[j] and gap(hues[i], hues[j]) < min_gap]
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("instance", nargs="?", default="tcl_jouet.json")
    parser.add_argument("--k", type=int, help="variante 2 avec K couleurs")
    parser.add_argument("--distance2", action="store_true")
    parser.add_argument("--all-different", action="store_true")
    parser.add_argument("--max-per-color", type=int)
    parser.add_argument("--min-gap", type=float, help="écart de teinte minimal")
    parser.add_argument("--dsatur", action="store_true",
                        help="part d'une coloration gloutonne DSATUR")
    parser.add_argument("--clique", action="store_true",
                        help="cherche d'abord une clique (borne inférieure)")
    args = parser.parse_args()
    if args.dsatur and (args.k is not None or args.min_gap is not None):
        parser.error("--dsatur est incompatible avec --k et --min-gap")

    inst = load_instance(args.instance)
    if args.max_per_color is not None:
        inst["max_per_color"] = args.max_per_color
    options = {"K": args.k, "distance2": args.distance2,
               "all_different": args.all_different,
               "capacity": args.max_per_color is not None,
               "min_gap": args.min_gap}
    res = solve(inst, use_dsatur=args.dsatur, use_clique=args.clique, **options)
    print(f"Statut : {res['status']} | couleurs : {res['n_colors']} | "
          f"conflits : {res['n_conflicts']} | temps : {res['time']:.3f} s")
    if res["colors"] is None:
        return
    names = inst.get("node_names", range(inst["n_nodes"]))
    for c in sorted(set(res["colors"])):
        group = [str(nm) for nm, col in zip(names, res["colors"]) if col == c]
        print(f"  couleur {c} : {', '.join(group)}")
    for i, j in check_coloring(inst, res["colors"]):
        print(f"  conflit : {names[i]} - {names[j]}")
    print("Contraintes dures violées :",
          len(check_options(inst, res["colors"], hues=res["hues"], **options)))


if __name__ == "__main__":
    main()
