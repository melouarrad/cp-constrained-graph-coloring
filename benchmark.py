"""Benchmark : instances x configurations x seeds, une ligne de CSV par essai.

    python3 benchmark.py                                  # toutes les DIMACS
    python3 benchmark.py donnees/tcl_complet.json --configs propre distance2
    python3 benchmark.py myciel5 --configs k=5 distance2+max-per-color=3 --seeds 0 1 2

Un essai déjà présent dans le CSV de sortie n'est pas relancé.
"""
import argparse
import csv
import os
from pathlib import Path

from graph_loader import load_instance
from model_cp_sat import check_options, dsatur, solve

DOSSIER = Path("instances")
RESULTATS = Path("resultats")
CHAMPS = ["instance", "configuration", "n", "m", "chi", "borne_inf", "dsatur",
          "couleurs", "conflits", "violations", "statut", "temps_s", "branches",
          "verdict", "limite_s", "workers", "seed", "symetrie", "option_dsatur",
          "clique", "option_clique"]
# Valeurs des colonnes absentes des CSV plus anciens.
ANCIENS = {"configuration": "propre", "option_dsatur": "False", "option_clique": "False"}


def lire_config(texte):
    """'distance2+max-per-color=3' -> (nom, options de solve, max_per_color)."""
    options, maximum, noms = {}, None, []
    for partie in texte.lower().replace("_", "-").split("+"):
        nom, egal, valeur = partie.partition("=")
        try:
            if nom == "propre" and not egal and "+" not in texte:
                pass
            elif nom == "distance2" and not egal:
                options["distance2"] = True
            elif nom == "all-different" and not egal:
                options["all_different"] = True
            elif nom == "max-per-color" and int(valeur) >= 1:
                maximum = int(valeur)
                options["capacity"] = True
                partie = f"{nom}={maximum}"
            elif nom == "min-gap" and float(valeur) >= 0:
                options["min_gap"] = float(valeur)
                partie = f"{nom}={float(valeur):g}"
            elif nom == "k" and int(valeur) >= 1:
                options["K"] = int(valeur)
                partie = f"{nom}={int(valeur)}"
            else:
                raise ValueError
        except ValueError:
            raise argparse.ArgumentTypeError(
                f"« {partie} » : attendu propre, distance2, all-different, "
                "max-per-color=N, min-gap=X ou k=N, combinables avec +") from None
        if nom in [x.partition("=")[0] for x in noms]:
            raise argparse.ArgumentTypeError(f"« {nom} » répété dans {texte}")
        noms.append(partie)
    # Nom trié : a+b et b+a sont le même essai pour la reprise.
    return "+".join(sorted(noms)), options, maximum


def cle(r):
    """Ce qui identifie un essai pour la reprise."""
    return (r["instance"], r["configuration"], float(r["limite_s"]),
            int(r["workers"]), int(r["seed"]), str(r["symetrie"]),
            str(r["option_dsatur"]), str(r["option_clique"]))


def preparer_sortie(path):
    """Retourne les essais déjà faits. Met au format actuel un CSV plus ancien
    ou coupé en pleine écriture, en gardant toutes ses lignes complètes."""
    if not path.exists() or path.stat().st_size == 0:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            csv.DictWriter(f, CHAMPS, delimiter=";").writeheader()
        return set()
    with open(path, newline="", encoding="utf-8-sig") as f:
        contenu = f.read()
    lecteur = csv.DictReader(contenu.splitlines(), delimiter=";")
    entete = lecteur.fieldnames or []
    if not {"instance", "limite_s", "workers", "seed", "symetrie"} <= set(entete) <= set(CHAMPS):
        raise SystemExit(f"{path} n'est pas un CSV de ce benchmark : choisis une autre sortie")
    lignes = list(lecteur)
    coupee = not contenu.endswith("\n")
    if coupee and lignes:
        lignes.pop()  # dernière ligne incomplète : l'essai sera relancé
    lignes = [{**ANCIENS, **r} for r in lignes]
    if coupee or entete != CHAMPS:
        provisoire = path.with_name(path.name + ".tmp")
        with open(provisoire, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, CHAMPS, delimiter=";", restval="")
            writer.writeheader()
            writer.writerows(lignes)
        os.replace(provisoire, path)
    return {cle(r) for r in lignes}


def verdict(res, violations, chi, options):
    """Compare le résultat au chi connu (None sinon). 'ERREUR' = à examiner."""
    if res["status"] == "INFEASIBLE":
        # Sans option, une coloration propre existe toujours.
        return "infaisable" if options else "ERREUR : infaisable"
    if res["colors"] is None:
        return "aucune solution"
    if violations:
        return "ERREUR : solution invalide"
    optimal = res["status"] == "OPTIMAL"
    if "K" in options:
        return "conflits minimaux" if optimal else "conflits non prouvés"
    if chi is not None:
        # Une contrainte de plus ne peut pas faire descendre sous chi.
        ecart = res["n_colors"] - chi
        if ecart < 0 or (not options and res["bound"] > chi):
            return "ERREUR : contredit chi"
        if not options:
            if ecart > 0:
                return f"chi + {ecart}"
            return "chi prouvé" if optimal else "chi atteint"
    return "optimal" if optimal else "non prouvé"


def charger(nom, connus):
    """Retourne (nom, instance, chi ou None) pour un nom DIMACS ou un fichier."""
    if nom not in connus:
        return Path(nom).stem, load_instance(nom), None
    inst = load_instance(DOSSIER / f"{nom}.col")
    attendu = int(connus[nom]["n"]), int(connus[nom]["m"])
    if (inst["n_nodes"], len(inst["edges"])) != attendu:
        raise SystemExit(f"{nom} : n ou m différent de chi.csv")
    return nom, inst, int(connus[nom]["chi"])


def essai(nom, inst, chi, config, seed, args, use_dsatur):
    """Lance un essai et retourne sa ligne de CSV."""
    nom_config, options, maximum = config
    if maximum is not None:
        inst = {**inst, "max_per_color": maximum}
    # Point de comparaison, calculé même sans --dsatur. Il ne s'applique ni aux
    # conflits (k) ni aux teintes (min-gap).
    glouton = "-"
    if "K" not in options and "min_gap" not in options:
        glouton = max(dsatur(inst, **options), default=-1) + 1
    res = solve(inst, time_limit=args.temps,
                params={"num_workers": args.workers, "random_seed": seed},
                break_symmetry=not args.sans_symetrie, use_dsatur=use_dsatur,
                use_clique=args.clique, **options)
    trouve = res["colors"] is not None
    violations = "-"
    if trouve:
        violations = len(check_options(inst, res["colors"], hues=res["hues"], **options))
        if "K" not in options:
            violations += res["n_conflicts"]
    return {
        "instance": nom, "configuration": nom_config,
        "n": inst["n_nodes"], "m": len(inst["edges"]),
        "chi": "-" if chi is None else chi,
        "borne_inf": "-" if res["status"] == "INFEASIBLE" else res["bound"],
        "dsatur": glouton,
        "couleurs": res["n_colors"] if trouve else "-",
        "conflits": res["n_conflicts"] if trouve else "-",
        "violations": violations, "statut": res["status"],
        "temps_s": round(res["time"], 3), "branches": res["branches"],
        "verdict": verdict(res, violations, chi, options),
        "limite_s": args.temps, "workers": args.workers, "seed": seed,
        "symetrie": not args.sans_symetrie, "option_dsatur": use_dsatur,
        "clique": res["clique"] if args.clique else "-",
        "option_clique": args.clique}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("instances", nargs="*",
                        help="noms DIMACS sans .col, ou fichiers .json / .col "
                             "(par défaut : toutes les DIMACS)")
    parser.add_argument("--configs", nargs="+", type=lire_config,
                        default=[lire_config("propre")], metavar="CONFIG",
                        help="propre, distance2, all-different, max-per-color=N, "
                             "min-gap=X, k=N ; se combinent avec +")
    parser.add_argument("--temps", type=float, default=60,
                        help="limite par essai, en secondes")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--seeds", "--seed", nargs="+", type=int, default=[0])
    parser.add_argument("--sans-symetrie", action="store_true",
                        help="désactive la cassure de symétrie")
    parser.add_argument("--dsatur", action="store_true",
                        help="part d'une coloration gloutonne DSATUR "
                             "(sans effet avec k et min-gap)")
    parser.add_argument("--clique", action="store_true",
                        help="cherche d'abord une clique : borne inférieure et "
                             "meilleure cassure de symétrie")
    parser.add_argument("-o", "--sortie", type=Path,
                        help="par défaut resultats/dimacs/resultats_dimacs.csv pour "
                             "les DIMACS sans option, sinon resultats/benchmark.csv")
    args = parser.parse_args()

    with open(DOSSIER / "chi.csv", newline="", encoding="utf-8-sig") as f:
        connus = {r["instance"]: r for r in csv.DictReader(f, delimiter=";")}
    noms = args.instances or list(connus)
    inconnus = [x for x in noms if x not in connus and not Path(x).is_file()]
    if inconnus:
        parser.error("ni dans chi.csv ni un fichier : " + ", ".join(inconnus))
    if args.sortie is None:
        # graphique_benchmark.py attend une seule ligne par instance ici.
        simple = (all(x in connus for x in noms) and args.seeds == [0]
                  and all(not c[1] for c in args.configs)
                  and not args.dsatur and not args.clique and not args.sans_symetrie)
        args.sortie = RESULTATS / ("dimacs/resultats_dimacs.csv" if simple else "benchmark.csv")

    instances = [charger(x, connus) for x in noms]
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    faits = preparer_sortie(args.sortie)
    erreurs = sautes = 0
    print(f"{'Instance':16}{'Configuration':28}{'Seed':>4}{'chi':>5}{'Borne':>7}"
          f"{'DSATUR':>8}{'Coul.':>7}{'Conf.':>7}{'Temps':>9}  {'Statut':12}Verdict")
    with open(args.sortie, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, CHAMPS, delimiter=";")
        for nom, inst, chi in instances:
            for config in args.configs:
                use_dsatur = args.dsatur and not {"K", "min_gap"} & set(config[1])
                for seed in args.seeds:
                    identite = cle({
                        "instance": nom, "configuration": config[0],
                        "limite_s": args.temps, "workers": args.workers,
                        "seed": seed, "symetrie": not args.sans_symetrie,
                        "option_dsatur": use_dsatur,
                        "option_clique": args.clique})
                    if identite in faits:
                        sautes += 1
                        continue
                    r = essai(nom, inst, chi, config, seed, args, use_dsatur)
                    erreurs += r["verdict"].startswith("ERREUR")
                    print(f"{nom:16}{config[0]:28}{seed:>4}{r['chi']:>5}"
                          f"{r['borne_inf']:>7}{r['dsatur']:>8}{r['couleurs']:>7}"
                          f"{r['conflits']:>7}{r['temps_s']:>8.2f}s"
                          f"  {r['statut']:12}{r['verdict']}", flush=True)
                    writer.writerow(r)
                    f.flush()  # les essais finis survivent à une interruption
                    faits.add(identite)
    if sautes:
        print(f"\n{sautes} essai(s) déjà dans le CSV, non relancé(s)")
    print(f"\nRésultats : {args.sortie}")
    if erreurs:
        raise SystemExit(f"{erreurs} résultat(s) à examiner")


if __name__ == "__main__":
    main()
