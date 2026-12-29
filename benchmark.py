"""Benchmark DIMACS : coloration minimale comparée aux chi de instances/chi.csv."""
import argparse
import csv
from pathlib import Path

from graph_loader import load_instance
from model_cp_sat import dsatur, solve

DOSSIER = Path("instances")


def verdict(res, violations, chi):
    """Compare le résultat au chi connu. 'ERREUR' = à examiner."""
    if res["colors"] is None:
        return "aucune solution"
    if violations:
        return "ERREUR : solution invalide"
    ecart = res["n_colors"] - chi
    if ecart < 0 or res["bound"] > chi:
        return "ERREUR : contredit chi"
    if ecart > 0:
        return f"chi + {ecart}"
    return "chi prouvé" if res["status"] == "OPTIMAL" else "chi atteint"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instances", nargs="*",
                        help="noms sans .col (par défaut : toutes)")
    parser.add_argument("--temps", type=float, default=60,
                        help="limite par instance, en secondes")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--sans-symetrie", action="store_true",
                        help="désactive la cassure de symétrie")
    parser.add_argument("--dsatur", action="store_true",
                        help="part d'une coloration gloutonne DSATUR")
    parser.add_argument("-o", "--sortie", default="resultats_dimacs.csv")
    args = parser.parse_args()

    with open(DOSSIER / "chi.csv", newline="", encoding="utf-8-sig") as f:
        connus = {r["instance"]: r for r in csv.DictReader(f, delimiter=";")}
    inconnus = set(args.instances) - set(connus)
    if inconnus:
        parser.error(f"absentes de chi.csv : {', '.join(sorted(inconnus))}")

    params = {"num_workers": args.workers, "random_seed": args.seed}
    print(f"{'Instance':12}{'n':>5}{'m':>7}{'chi':>5}{'Borne':>7}{'DSATUR':>8}{'Coul.':>7}"
          f"{'Temps':>9}{'Branches':>11}  {'Statut':10}Verdict")
    champs = ["instance", "n", "m", "chi", "borne_inf", "dsatur", "couleurs", "statut",
              "temps_s", "branches", "verdict", "limite_s", "workers", "seed",
              "symetrie", "option_dsatur"]
    erreurs = 0
    with open(args.sortie, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        writer.writeheader()
        for nom in args.instances or connus:
            inst = load_instance(DOSSIER / f"{nom}.col")
            n, m = inst["n_nodes"], len(inst["edges"])
            chi = int(connus[nom]["chi"])
            if (n, m) != (int(connus[nom]["n"]), int(connus[nom]["m"])):
                raise SystemExit(f"{nom} : n ou m différent de chi.csv")
            # Calculé même sans --dsatur, comme point de comparaison.
            glouton = max(dsatur(inst)) + 1
            res = solve(inst, time_limit=args.temps, params=params,
                        break_symmetry=not args.sans_symetrie,
                        use_dsatur=args.dsatur)
            v = verdict(res, res["n_conflicts"], chi)
            erreurs += v.startswith("ERREUR")
            couleurs = "-" if res["colors"] is None else res["n_colors"]
            print(f"{nom:12}{n:>5}{m:>7}{chi:>5}{res['bound']:>7}{glouton:>8}{couleurs:>7}"
                  f"{res['time']:>8.2f}s{res['branches']:>11}"
                  f"  {res['status']:10}{v}", flush=True)
            writer.writerow({
                "instance": nom, "n": n, "m": m, "chi": chi,
                "borne_inf": res["bound"], "dsatur": glouton, "couleurs": couleurs,
                "statut": res["status"], "temps_s": round(res["time"], 3),
                "branches": res["branches"], "verdict": v,
                "limite_s": args.temps, "workers": args.workers,
                "seed": args.seed, "symetrie": not args.sans_symetrie,
                "option_dsatur": args.dsatur})
            f.flush()  # les lignes déjà calculées survivent à une interruption
    print(f"\nCréé : {args.sortie}")
    if erreurs:
        raise SystemExit(f"{erreurs} résultat(s) à examiner")


if __name__ == "__main__":
    main()
