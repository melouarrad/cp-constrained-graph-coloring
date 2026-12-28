"""Construit une instance (format commun JSON) à partir des données TCL réelles.

    python3 arrets_vers_json.py                      # métro, funiculaire, tram
    python3 arrets_vers_json.py --bus -o donnees/tcl_complet.json
    python3 arrets_vers_json.py --comparer tcl_jouet.json
    python3 arrets_vers_json.py --bus --exclure PL1,PL2,PL3,PL4 -o donnees/tcl_jour.json

Sommet : une ligne. Arête : deux lignes desservent une même station.

Les arrêts du fichier sont des quais (un par sens, par mode...). Une station
regroupe les quais de même nom proches les uns des autres, plus les quais
à moins de --rayon mètres et les alias de ALIASES.

Lignes gardées : celles des tracés métro, funiculaire et tram, plus, avec
--bus, les bus dont nom_type_ligne vaut "Régulière", moins celles de --exclure
(par exemple les bus de nuit Pleine Lune, PL1 à PL4).
"""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import math
from pathlib import Path
import re

DONNEES = Path("donnees")
ARRETS = DONNEES / "sytral_tcl_sytral.tclarret.json"
TRACES = {"mf": DONNEES / "sytral_tcl_sytral.tcllignemf_2_0_0.json",
          "tram": DONNEES / "sytral_tcl_sytral.tcllignetram_2_0_0.json",
          "bus": DONNEES / "sytral_tcl_sytral.tcllignebus_2_0_0.json"}

# Quais d'une même station dont les noms diffèrent et qui sont éloignés.
ALIASES = [{"Gare Part-Dieu V.Merle", "Gare Part-Dieu Villette"}]

ORDRE_MODES = {"MET": 0, "FUN": 1, "TRA": 2, "BUS": 3}


def features(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))["features"]


def distance(p, q):
    """Distance approchée en mètres entre deux points (lon, lat) à Lyon."""
    return math.hypot((p[0] - q[0]) * 78_700, (p[1] - q[1]) * 111_200)


def lignes_gardees(bus, exclure=()):
    """Dictionnaire ligne -> mode (MET, FUN, TRA ou BUS)."""
    modes = {}
    for f in features(TRACES["mf"]) + features(TRACES["tram"]):
        p = f["properties"]
        modes[p["ligne"]] = p["famille_transport"]
    if bus:
        for f in features(TRACES["bus"]):
            p = f["properties"]
            if p["nom_type_ligne"] == "Régulière":
                modes[p["ligne"]] = "BUS"
    inconnues = set(exclure) - modes.keys()
    if inconnues:
        raise ValueError(f"Lignes à exclure inconnues : {', '.join(sorted(inconnues))}")
    for ligne in exclure:
        del modes[ligne]
    return modes


def quais(modes):
    """Liste de (nom, (lon, lat), lignes gardées desservies)."""
    result = []
    for f in features(ARRETS):
        p = f["properties"]
        lignes = {t.split(":")[0] for t in (p["desserte"] or "").split(",") if t}
        lignes &= modes.keys()
        if lignes:
            result.append((p["nom"], tuple(f["geometry"]["coordinates"]), lignes))
    return result


def stations(liste, rayon_nom, rayon):
    """Regroupe les quais en stations (union-find). Retourne les groupes."""
    parent = list(range(len(liste)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        parent[find(i)] = find(j)

    alias = {nom: k for k, groupe in enumerate(ALIASES) for nom in groupe}
    premier_alias = {}
    for i, (nom, _, _) in enumerate(liste):
        if nom in alias:
            union(i, premier_alias.setdefault(alias[nom], i))

    # Même nom et proches : on ne compare que les quais d'un même nom.
    par_nom = defaultdict(list)
    for i, (nom, _, _) in enumerate(liste):
        par_nom[nom].append(i)
    for indices in par_nom.values():
        for i, j in combinations(indices, 2):
            if distance(liste[i][1], liste[j][1]) <= rayon_nom:
                union(i, j)

    # Proches quel que soit le nom : grille de cases de côté rayon.
    if rayon > 0:
        case = lambda p: (int(p[0] * 78_700 // rayon), int(p[1] * 111_200 // rayon))
        grille = defaultdict(list)
        for i, (_, p, _) in enumerate(liste):
            grille[case(p)].append(i)
        for i, (_, p, _) in enumerate(liste):
            x, y = case(p)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in grille.get((x + dx, y + dy), ()):
                        if j > i and distance(p, liste[j][1]) <= rayon:
                            union(i, j)

    groupes = defaultdict(list)
    for i in range(len(liste)):
        groupes[find(i)].append(liste[i])
    return list(groupes.values())


def cle_tri(ligne, modes):
    """Métros, funiculaires, trams puis bus ; numéros dans l'ordre naturel."""
    morceaux = [int(m) if m.isdigit() else m for m in re.split(r"(\d+)", ligne)]
    return (ORDRE_MODES.get(modes[ligne], 9), [(isinstance(m, str), m) for m in morceaux])


def construire(bus=False, rayon_nom=400.0, rayon=0.0, exclure=()):
    modes = lignes_gardees(bus, exclure)
    groupes = stations(quais(modes), rayon_nom, rayon)

    noms = sorted({l for g in groupes for _, _, ls in g for l in ls},
                  key=lambda l: cle_tri(l, modes))
    index = {l: i for i, l in enumerate(noms)}

    par_arete = defaultdict(set)
    for g in groupes:
        nom_station = Counter(n for n, _, _ in g).most_common(1)[0][0]
        servies = sorted({l for _, _, ls in g for l in ls}, key=index.get)
        for a, b in combinations(servies, 2):
            par_arete[a, b].add(nom_station)

    aretes = sorted((index[a], index[b]) for a, b in par_arete)
    return {
        "n_nodes": len(noms),
        "edges": [list(e) for e in aretes],
        "priority_subset": [index[l] for l in noms if modes[l] == "MET"],
        "max_per_color": None,
        "node_names": noms,
        "node_modes": [modes[l] for l in noms],
        "edge_stations": {f"{a}-{b}": " / ".join(sorted(s))
                          for (a, b), s in sorted(par_arete.items(),
                                                  key=lambda kv: (index[kv[0][0]], index[kv[0][1]]))},
    }


def resume(inst):
    n, m = inst["n_nodes"], len(inst["edges"])
    degre = Counter(v for e in inst["edges"] for v in e)
    densite = 2 * m / (n * (n - 1)) if n > 1 else 0
    print(f"{n} lignes, {m} arêtes, densité {densite:.3f}, "
          f"degré max {max(degre.values(), default=0)}")
    print("Par mode :", dict(Counter(inst["node_modes"])))
    isolees = [inst["node_names"][v] for v in range(n) if v not in degre]
    if isolees:
        print("Lignes sans correspondance :", ", ".join(isolees))


def comparer(inst, chemin):
    """Différences d'arêtes avec une autre instance, par nom de ligne."""
    autre = json.loads(Path(chemin).read_text(encoding="utf-8"))

    def paires(i):
        nm = i["node_names"]
        return {frozenset((nm[a], nm[b])) for a, b in i["edges"]}

    communs = set(inst["node_names"]) & set(autre["node_names"])
    ici = {p for p in paires(inst) if p <= communs}
    la = {p for p in paires(autre) if p <= communs}
    fmt = lambda s: ", ".join(sorted("-".join(sorted(p)) for p in s)) or "aucune"
    print(f"Comparaison avec {chemin} ({len(communs)} lignes communes) :")
    print("  absentes ici :", fmt(la - ici))
    print("  en plus ici  :", fmt(ici - la))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-o", "--sortie", default=None,
                        help="fichier JSON produit (défaut : donnees/tcl_metro_tram.json, "
                             "ou donnees/tcl_complet.json avec --bus)")
    parser.add_argument("--bus", action="store_true", help="ajouter les bus réguliers")
    parser.add_argument("--rayon-nom", type=float, default=400.0,
                        help="quais de même nom regroupés jusqu'à cette distance (m)")
    parser.add_argument("--rayon", type=float, default=0.0,
                        help="quais regroupés quel que soit leur nom jusqu'à cette distance (m)")
    parser.add_argument("--exclure", default="",
                        help="lignes à retirer, séparées par des virgules (ex. PL1,PL2)")
    parser.add_argument("--comparer", help="instance JSON à comparer (ex. tcl_jouet.json)")
    args = parser.parse_args()

    exclure = [l.strip() for l in args.exclure.split(",") if l.strip()]
    inst = construire(args.bus, args.rayon_nom, args.rayon, exclure)
    sortie = Path(args.sortie or DONNEES / ("tcl_complet.json" if args.bus
                                            else "tcl_metro_tram.json"))
    sortie.write_text(json.dumps(inst, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Instance écrite :", sortie)
    resume(inst)
    if args.comparer:
        comparer(inst, args.comparer)


if __name__ == "__main__":
    main()
