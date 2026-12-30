"""Lance toutes les configurations : tableau, resultats/jouet.csv et cartes."""
import csv
import os
from pathlib import Path
import subprocess
import sys

from graph_loader import load_instance
from model_cp_sat import check_options, solve

OUT_DIR = Path("cartes")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CSV_PATH = Path("resultats/jouet.csv")
CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

CONFIGS = [
    ("Coloration propre", []),
    ("K = 5", ["--k", "5"]),
    ("K = 3", ["--k", "3"]),
    ("Distance-2", ["--distance2"]),
    ("Métros différents", ["--all-different"]),
    ("Max 3 par couleur", ["--max-per-color", "3"]),
    ("Teintes écartées", ["--min-gap", "60"]),
    ("Distance-2 + teintes", ["--distance2", "--min-gap", "40"]),
    ("K = 3 + métros différents", ["--k", "3", "--all-different"]),
]


def options_of(args, inst):
    options = {}
    it = iter(args)
    for flag in it:
        if flag == "--k":
            options["K"] = int(next(it))
        elif flag == "--distance2":
            options["distance2"] = True
        elif flag == "--all-different":
            options["all_different"] = True
        elif flag == "--max-per-color":
            inst["max_per_color"] = int(next(it))
            options["capacity"] = True
        elif flag == "--min-gap":
            options["min_gap"] = float(next(it))
    return options


rows = []
print(f"{'Configuration':28}{'Statut':12}{'Couleurs':>9}{'Conflits':>9}{'Violations':>11}")
for name, args in CONFIGS:
    inst = load_instance("tcl_jouet.json")
    options = options_of(args, inst)
    res = solve(inst, **options)
    found = res["colors"] is not None
    violations = (
        len(check_options(inst, res["colors"], hues=res["hues"], **options))
        if found
        else "-"
    )
    row = {
        "configuration": name,
        "statut": res["status"],
        "couleurs": res["n_colors"] if found else "-",
        "conflits": res["n_conflicts"] if found else "-",
        "violations": violations,
        "temps_s": round(res["time"], 3),
    }
    rows.append(row)
    print(
        f"{name:28}{row['statut']:12}{row['couleurs']!s:>9}"
        f"{row['conflits']!s:>9}{violations!s:>11}"
    )
    if found:
        subprocess.run(
            [sys.executable, "carte.py", *args],
            check=True,
            env={**os.environ, "MPLBACKEND": "Agg"},
            stdout=subprocess.DEVNULL,
        )
        for png in Path(".").glob("carte*.png"):
            png.replace(OUT_DIR / png.name)

if rows:
    with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter=";")
        writer.writeheader()
        writer.writerows(rows)

print(f"\nCréés : {CSV_PATH} et les images dans {OUT_DIR}/")