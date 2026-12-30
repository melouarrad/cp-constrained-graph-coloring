"""Graphique du benchmark : borne inférieure, chi connu, couleurs trouvées.

    python graphique_benchmark.py                 # sans et avec DSATUR
    python graphique_benchmark.py mon_run.csv     # un ou plusieurs CSV
"""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt

BLEU, ORANGE = "#257de0", "#f47230"
ENCRE, GRIS, GRILLE = "#191919", "#666666", "#e7e7e7"


def lire(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["instance"]: r for r in csv.DictReader(f, delimiter=";")}


def titre(path, lignes):
    r = next(iter(lignes.values()))
    # Les CSV antérieurs à l'option n'ont pas la colonne option_dsatur.
    nom = "Avec DSATUR" if r.get("option_dsatur") == "True" else "Sans DSATUR"
    if r.get("option_clique") == "True":
        nom += " et clique"
    prouves = sum(x["statut"] == "OPTIMAL" for x in lignes.values())
    return f"{nom} : {prouves} prouvées sur {len(lignes)}"


def conclusion(r):
    if r["couleurs"] == "-":
        return "aucune solution"
    ecart = int(r["couleurs"]) - int(r["chi"])
    if ecart > 0:
        return f"{ecart} de trop"
    return "prouvé" if r["statut"] == "OPTIMAL" else "non prouvé"


def dessiner(ax, noms, lignes, limite):
    for y, nom in enumerate(noms):
        r = lignes.get(nom)
        if r is None:
            continue
        chi, borne = int(r["chi"]), int(r["borne_inf"])
        trouve = None if r["couleurs"] == "-" else int(r["couleurs"])
        droite = max(chi, trouve or 0)
        ax.plot([borne, droite], [y, y], color="#c2c2c2", lw=2, zorder=1,
                ls="-" if trouve else ":")
        ax.scatter(borne, y, s=130, facecolors="white", edgecolors=BLEU,
                   linewidths=2, zorder=2)
        if trouve:
            ax.scatter(trouve, y, s=48, color=ORANGE, zorder=3)
        ax.plot([chi, chi], [y - .36, y + .36], color=ENCRE, lw=2, zorder=4)
        texte = conclusion(r)
        ax.text(droite + 1, y, texte, va="center", fontsize=9,
                color=GRIS if texte == "prouvé" else ENCRE,
                fontweight="normal" if texte == "prouvé" else "bold")
    ax.set_xlim(0, limite)
    ax.set_ylim(len(noms) - .4, -.6)
    ax.set_xlabel("Nombre de couleurs", color=GRIS)
    ax.set_yticks(range(len(noms)), noms)
    ax.tick_params(length=0, colors=GRIS)
    ax.tick_params(axis="y", labelcolor=ENCRE)
    ax.grid(axis="x", color=GRILLE, lw=.8)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", nargs="*", default=[
        "resultats/dimacs/resultats_dimacs.csv",
        "resultats/dimacs/resultats_dimacs_dsatur.csv"])
    parser.add_argument("-o", "--sortie", default="cartes/benchmark.png")
    args = parser.parse_args()

    series = [lire(p) for p in args.csv]
    # Même axe partout, avec de la place à droite pour les verdicts.
    limite_x = 8 + max(int(r[c]) for s in series for r in s.values()
                       for c in ("chi", "couleurs") if r[c] != "-")
    noms = list(dict.fromkeys(n for s in series for n in s))
    fig, axes = plt.subplots(1, len(series), sharey=True, squeeze=False,
                             figsize=(1.5 + 5.8 * len(series),
                                      2 + .36 * len(noms)))
    for ax, path, lignes in zip(axes[0], args.csv, series):
        dessiner(ax, noms, lignes, limite_x)
        ax.set_title(titre(path, lignes), loc="left", fontsize=11,
                     fontweight="bold", color=ENCRE)
    legende = [
        plt.Line2D([], [], ls="", marker="o", ms=11, mfc="white", mec=BLEU,
                   mew=2, label="Borne inférieure prouvée"),
        plt.Line2D([], [], ls="", marker="|", ms=14, mew=2, color=ENCRE,
                   label="χ connu"),
        plt.Line2D([], [], ls="", marker="o", ms=7, color=ORANGE,
                   label="Couleurs trouvées"),
    ]
    limite = next(iter(series[0].values()))["limite_s"]
    fig.legend(handles=legende, loc="upper left", ncols=3, frameon=False,
               bbox_to_anchor=(.005, .955), labelcolor=GRIS)
    fig.suptitle(f"Benchmark DIMACS, {limite} s max par instance",
                 x=.012, y=.985, ha="left", fontsize=14, color=ENCRE)
    fig.tight_layout(rect=(0, 0, 1, .95))
    Path(args.sortie).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.sortie, dpi=150, facecolor="white")
    print("Image enregistrée :", args.sortie)


if __name__ == "__main__":
    main()
