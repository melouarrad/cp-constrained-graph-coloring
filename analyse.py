"""Graphiques et tableau principal, à partir des CSV de resultats/.

    python3 analyse.py

Écrit cartes/contraintes.png, cartes/conflits_k.png et resultats/tableau.md.
Avec les données TCL de donnees/ (voir README), écrit aussi
resultats/couleurs_officielles.md.
"""
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median

import matplotlib.pyplot as plt

from graph_loader import load_instance
from graphique_benchmark import BLEU, ENCRE, GRILLE, GRIS, ORANGE
from model_cp_sat import clique_conflicts

RESULTATS = Path("resultats")
CARTES = Path("cartes")
RESEAU = Path("donnees/tcl_complet.json")
TRACES = [Path(f"donnees/sytral_tcl_sytral.tclligne{mode}_2_0_0.json")
          for mode in ("mf", "tram", "bus")]
NOMS = {"propre": "Sans contrainte", "all-different": "Métros différents",
        "distance2": "Distance-2"}


def lire(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{"configuration": "propre", "option_dsatur": "False",
                 "option_clique": "False", **r}
                for r in csv.DictReader(f, delimiter=";")]


def grouper(lignes, *champs):
    groupes = {}
    for r in lignes:
        groupes.setdefault(tuple(r[c] for c in champs), []).append(r)
    return groupes


def nom_config(config):
    noms = []
    for partie in config.split("+"):
        nom, _, valeur = partie.partition("=")
        noms.append(f"Max {valeur} lignes par couleur" if nom == "max-per-color"
                    else NOMS.get(nom, partie))
    return " + ".join([noms[0]] + [n.lower() for n in noms[1:]])


def etendue(valeurs):
    """'18' si toutes les valeurs sont égales, sinon '19 à 20'."""
    bas, haut = min(valeurs), max(valeurs)
    return str(bas) if bas == haut else f"{bas} à {haut}"


def nombre(x, decimales):
    return f"{x:.{decimales}f}".replace(".", ",")


def resume(lignes):
    """(couleurs, optimum prouvé, temps médian) sur les seeds d'un même essai."""
    trouves = [int(r["couleurs"]) for r in lignes if r["couleurs"] != "-"]
    couleurs = etendue(trouves) if trouves else "aucune"
    if trouves and len(trouves) < len(lignes):
        couleurs += f" ({len(trouves)}/{len(lignes)} runs)"
    prouves = sum(r["statut"] == "OPTIMAL" for r in lignes)
    temps = median(float(r["temps_s"]) for r in lignes)
    return couleurs, f"{prouves}/{len(lignes)}", nombre(temps, 1 if temps >= 1 else 2)


def figure(titre, sous_titre, taille):
    fig, ax = plt.subplots(figsize=taille)
    fig.suptitle(titre, x=.02, y=.97, ha="left", fontsize=14, color=ENCRE)
    fig.text(.02, .875, sous_titre, fontsize=10, color=GRIS, va="center")
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, colors=GRIS)
    return fig, ax


def enregistrer(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)
    print("Créé :", path)


def graphique_contraintes(lignes, path):
    groupes = grouper(lignes, "configuration")
    base = min(int(r["couleurs"]) for r in groupes[("propre",)])
    lignes_graphe = []
    for (config,), rs in groupes.items():
        trouves = [int(r["couleurs"]) for r in rs if r["couleurs"] != "-"]
        if trouves:
            lignes_graphe.append((config, min(trouves), max(int(r["borne_inf"]) for r in rs),
                                  median(float(r["temps_s"]) for r in rs)))
    lignes_graphe.sort(key=lambda x: (x[1], x[3]))
    fig, ax = figure("Seule la distance-2 coûte des couleurs sur le réseau TCL"
                     if [x[0] for x in lignes_graphe if x[1] > base]
                     and all("distance2" in x[0] for x in lignes_graphe if x[1] > base)
                     else "Coût de chaque contrainte sur le réseau TCL",
                     f"Couleurs trouvées par CP-SAT ; temps médian sur "
                     f"{len(groupes[('propre',)])} seeds", (10, 4.4))
    for y, (config, couleurs, borne, temps) in enumerate(lignes_graphe):
        ax.barh(y, couleurs, height=.5, color=ORANGE)
        prouve = borne == couleurs
        if not prouve:
            ax.plot([borne, borne], [y - .36, y + .36], color=BLEU, lw=3)
        surcout = "" if config == "propre" else f"  (+{couleurs - base})"
        etat = f"prouvé en {nombre(temps, 1)} s" if prouve else f"non prouvé en {temps:.0f} s"
        ax.text(couleurs + 1.2, y, f"{couleurs}{surcout}", va="bottom",
                color=ENCRE, fontweight="bold", fontsize=10)
        ax.text(couleurs + 1.2, y + .04, etat, va="top", color=GRIS, fontsize=9)
    ax.set_yticks(range(len(lignes_graphe)), [nom_config(x[0]) for x in lignes_graphe])
    ax.tick_params(axis="y", labelcolor=ENCRE)
    ax.invert_yaxis()
    ax.set_xlim(0, max(x[1] for x in lignes_graphe) * 1.25)
    ax.grid(axis="x", color=GRILLE, lw=.8)
    ax.set_xlabel("Nombre de couleurs", color=GRIS)
    fig.tight_layout(rect=(0, 0, 1, .78))
    if any(x[1] != x[2] for x in lignes_graphe):
        fig.legend(handles=[
            plt.Rectangle((0, 0), 1, 1, color=ORANGE, label="Couleurs trouvées"),
            plt.Line2D([], [], color=BLEU, lw=0, marker="|", ms=13, mew=3,
                       label="Borne inférieure prouvée (si différente)")],
            loc="upper left", bbox_to_anchor=(.012, .85), ncols=2, frameon=False,
            labelcolor=GRIS)
        fig.subplots_adjust(top=.75)
    else:
        fig.subplots_adjust(top=.84)
    enregistrer(fig, path)


def graphique_k(lignes, clique, path):
    """clique : nombre de lignes toutes en correspondance entre elles."""
    points = {}
    for r in lignes:
        if not r["configuration"].startswith("k=") or r["conflits"] == "-":
            continue
        k, trouve = int(r["configuration"][2:]), int(r["conflits"])
        # Conflits inévitables rien que dans la clique.
        borne = max(int(r["borne_inf"]), clique_conflicts(clique, k))
        bas, haut, ancienne = points.get(k, (trouve, trouve, borne))
        points[k] = min(trouve, bas), max(trouve, haut), max(borne, ancienne)
    ks = sorted(points, reverse=True)
    trouves, pires, bornes = zip(*(points[k] for k in ks))
    seeds = len({r["seed"] for r in lignes})
    m = int(lignes[0]["m"])
    fig, ax = figure("Moins de couleurs, plus de conflits sur le réseau TCL",
                     f"Paires de lignes en correspondance ayant la même couleur, "
                     f"sur {m} ; {lignes[0]['limite_s'].removesuffix('.0')} s max par essai, "
                     f"{seeds} seed{'s' if seeds > 1 else ''}",
                     (10, 5.4))
    ax.fill_between(ks, bornes, trouves, color=GRILLE, alpha=.55, lw=0)
    ax.plot(ks, trouves, color=ORANGE, lw=2, marker="o", ms=7, clip_on=False,
            label="Meilleure solution trouvée (chiffre)")
    if pires != trouves:
        ecarts = [(k, a, b) for k, a, b in zip(ks, trouves, pires) if a != b]
        ax.vlines(*zip(*ecarts), color=ORANGE, lw=2)
        ax.plot([e[0] for e in ecarts], [e[2] for e in ecarts], color=ORANGE, lw=0, marker="_", ms=12, mew=2,
                label="Moins bon des seeds")
    ax.plot(ks, bornes, color=BLEU, lw=2, marker="o", ms=6, mfc="white", mew=2,
            clip_on=False, label="Borne inférieure prouvée")
    for k, trouve, pire in zip(ks, trouves, pires):
        ax.annotate(str(trouve), (k, pire), (-6, 8), textcoords="offset points",
                    ha="center", color=ENCRE, fontsize=10)
    ax.set_xticks(ks)
    ax.tick_params(axis="x", pad=9)
    ax.invert_xaxis()
    ax.set_ylim(0, max(pires) * 1.1)
    ax.grid(axis="y", color=GRILLE, lw=.8)
    ax.set_xlabel("Nombre de couleurs autorisées (K)", color=GRIS)
    ax.set_ylabel("Conflits", color=GRIS)
    fig.legend(loc="upper left", bbox_to_anchor=(.012, .86), ncols=3,
               frameon=False, labelcolor=GRIS)
    fig.tight_layout(rect=(0, 0, 1, .81))
    fig.subplots_adjust(top=.75)
    enregistrer(fig, path)


def lire_dimacs():
    """Runs DIMACS sans contrainte. Un run incomplet est écarté."""
    lignes = [r for p in sorted((RESULTATS / "dimacs").glob("*.csv")) for r in lire(p)
              if r["configuration"] == "propre" and r["symetrie"] == "True"]
    runs = grouper(lignes, "option_dsatur", "option_clique", "seed",
                   "limite_s", "workers")
    complet = max(len({r["instance"] for r in rs}) for rs in runs.values())
    gardees = []
    for (_, _, seed, *_), rs in runs.items():
        if len({r["instance"] for r in rs}) == complet:
            gardees += rs
        else:
            print(f"Écarté : run DIMACS seed {seed} incomplet ({len(rs)}/{complet} instances)")
    return gardees


def ligne_md(cellules):
    return "| " + " | ".join(map(str, cellules)) + " |"


def tableau(dimacs, tcl, path):
    textes = ["# Tableau principal", "",
              "Généré par `python3 analyse.py`. CP-SAT : "
              f"{dimacs[0]['limite_s'].removesuffix('.0')} s max par essai, "
              f"{dimacs[0]['workers']} workers. Temps médian en secondes ; "
              "« prouvé » = nombre de seeds où l'optimum est prouvé.", "",
              "## Sans contrainte", "",
              "« Départ » = CP-SAT part de la solution DSATUR ; « clique » = il reçoit en "
              "plus une borne inférieure par clique. χ : valeur connue "
              "(DIMACS) ou prouvée ici (TCL, en italique).", "",
              ligne_md(["Instance", "n", "m", "Densité", "χ", "DSATUR",
                        "CP-SAT sans départ", "prouvé", "temps",
                        "CP-SAT avec départ", "prouvé", "temps",
                        "départ + clique", "prouvé", "temps"]),
              "|---|" + "---:|" * 14]
    propres = dimacs + [r for r in tcl if r["configuration"] == "propre"]
    for (nom,), rs in grouper(propres, "instance").items():
        n, m = int(rs[0]["n"]), int(rs[0]["m"])
        chi = rs[0]["chi"]
        if chi == "-":
            prouves = {r["couleurs"] for r in rs if r["statut"] == "OPTIMAL"}
            chi = f"*{prouves.pop()}*" if prouves else "?"
        glouton = next(r["dsatur"] for r in rs if r.get("dsatur"))
        cellules = [nom, n, m, nombre(2 * m / (n * (n - 1)), 2), chi, glouton]
        for options in (("False", "False"), ("True", "False"), ("True", "True")):
            choisies = [r for r in rs
                        if (r["option_dsatur"], r["option_clique"]) == options]
            cellules += resume(choisies) if choisies else ["–"] * 3
        textes.append(ligne_md(cellules))
    textes += ["", "## Coût des contraintes sur le TCL complet", "",
               "CP-SAT part toujours de la solution DSATUR.", "",
               ligne_md(["Contrainte", "DSATUR", "CP-SAT", "Clique",
                         "Borne sans clique", "prouvé", "temps",
                         "Borne avec clique", "prouvé", "temps"]),
               "|---|" + "---:|" * 9]
    for (config,), rs in grouper(tcl, "configuration").items():
        cellules = [nom_config(config), rs[0]["dsatur"], resume(rs)[0],
                    next(r["clique"] for r in rs if r["option_clique"] == "True")]
        for option in ("False", "True"):
            choisies = [r for r in rs if r["option_clique"] == option]
            cellules += [max(int(r["borne_inf"]) for r in choisies),
                         *resume(choisies)[1:]]
        textes.append(ligne_md(cellules))
    path.write_text("\n".join(textes) + "\n", encoding="utf-8")
    print("Créé :", path)


def lire_couleurs_officielles():
    """Ligne -> couleur_hex, d'après les tracés TCL."""
    couleurs = {}
    for path in TRACES:
        for trace in json.loads(path.read_text(encoding="utf-8"))["features"]:
            p = trace["properties"]
            couleur = p["couleur_hex"].upper()
            if couleurs.setdefault(p["ligne"], couleur) != couleur:
                raise ValueError(f"{p['ligne']} : plusieurs couleurs officielles")
    return couleurs


def couleurs_officielles(tcl_k, chi, path):
    """Compare les couleurs officielles aux solutions de CP-SAT."""
    absents = [str(p) for p in [RESEAU, *TRACES] if not p.is_file()]
    if absents:
        print(f"Non recalculé : {path} (il manque {', '.join(absents)})")
        return
    inst = load_instance(RESEAU)
    noms, modes, m = inst["node_names"], inst["node_modes"], len(inst["edges"])
    officielles = lire_couleurs_officielles()
    couleurs = [officielles[nom] for nom in noms]
    conflits = [(i, j) for i, j in inst["edges"] if couleurs[i] == couleurs[j]]
    avec_bus = sum("BUS" in (modes[i], modes[j]) for i, j in conflits)
    # Mêmes couleurs, réparties au hasard entre les lignes.
    n = len(noms)
    hasard = m * sum(c * (c - 1) for c in Counter(couleurs).values()) / (n * (n - 1))
    k12 = min(int(r["conflits"]) for r in tcl_k if r["configuration"] == "k=12")

    def ligne(nom, k, c):
        return ligne_md([nom, k, c, nombre(100 * c / m, 1) + " %"])

    textes = ["# Couleurs officielles du réseau TCL", "",
              "Généré par `python3 analyse.py`, d'après le champ `couleur_hex` des "
              "tracés TCL.", "",
              f"Un conflit = deux lignes en correspondance de même couleur, sur {m} "
              "correspondances.", "",
              ligne_md(["", "Couleurs", "Conflits", "Part"]), "|---|---:|---:|---:|",
              ligne("Couleurs officielles", len(set(couleurs)), len(conflits)),
              ligne("CP-SAT, sans conflit", chi, 0),
              ligne("CP-SAT, 12 couleurs (meilleur des seeds)", 12, k12), "",
              f"- Conflits officiels impliquant au moins un bus : {avec_bus} sur "
              f"{len(conflits)}.",
              "- Avec les mêmes couleurs réparties au hasard, on attendrait environ "
              f"{hasard:.0f} conflits.",
              "- Le compte porte sur les codes exacts : deux teintes presque "
              "identiques comptent pour deux couleurs.", "",
              "## Conflits des couleurs officielles", "",
              ligne_md(["Ligne", "Ligne", "Couleur"]), "|---|---|---|"]
    textes += [ligne_md([noms[i], noms[j], f"`{couleurs[i]}`"]) for i, j in conflits]
    path.write_text("\n".join(textes) + "\n", encoding="utf-8")
    print("Créé :", path)


def main():
    tcl = lire(RESULTATS / "tcl_contraintes.csv")
    chi = min(int(r["couleurs"]) for r in tcl
              if r["configuration"] == "propre" and r["statut"] == "OPTIMAL")
    avec_clique = [r for r in tcl if r["option_clique"] == "True"]
    clique = max(int(r["clique"]) for r in avec_clique
                 if r["configuration"] == "propre")
    graphique_contraintes(avec_clique, CARTES / "contraintes.png")
    tcl_k = lire(RESULTATS / "tcl_k.csv")
    graphique_k(tcl_k, clique, CARTES / "conflits_k.png")
    tableau(lire_dimacs(), tcl, RESULTATS / "tableau.md")
    couleurs_officielles(tcl_k, chi, RESULTATS / "couleurs_officielles.md")


if __name__ == "__main__":
    main()
