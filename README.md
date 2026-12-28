# Coloration du réseau TCL (CP-SAT)

## Lancer

    pip install -r requirements.txt
    python model_cp_sat.py                  # instance TCL jouet
    python model_cp_sat.py instance.col     # instance DIMACS

## Format commun des instances (JSON)

| Champ | Contenu |
|---|---|
| `n_nodes` | nombre de sommets |
| `edges` | liste de paires `[i, j]`, sommets numérotés à partir de 0 |
| `priority_subset` | sommets devant avoir des couleurs distinctes |
| `max_per_color` | entier, ou `null` si pas de limite |

Champs facultatifs : `node_names`, `edge_stations` (justification des arêtes).

## Instance jouet

Sommets : métros A à D, funiculaires F1 et F2, trams T1 à T7.
Arête : les deux lignes ont une station ou une correspondance commune.
Saisie à la main : à recouper avec le GTFS TCL. T9 et T10 sont à ajouter
s'ils sont en service.

## Variantes et contraintes

    python model_cp_sat.py --k 5              # variante 2 : min. des conflits
    python model_cp_sat.py --distance2
    python model_cp_sat.py --all-different    # sur priority_subset
    python model_cp_sat.py --max-per-color 3

Les options se combinent. En variante 2, seule l'adjacence est relâchée : les
autres contraintes restent dures, le modèle peut donc être INFEASIBLE.

Depuis Python (benchmark) :

    solve(inst, K=5, distance2=True, params={"num_workers": 1})

## Tout tester

    python tout_tester.py                       # tableau, resultats.csv, cartes
    python model_cp_sat.py --min-gap 60         # teintes proches interdites

## Données TCL réelles (non versionnées)

À télécharger sur data.grandlyon.com au format GeoJSON, projection
RGF93 (EPSG:4171), puis à placer dans `donnees/` (ignoré par Git) :

- `sytral_tcl_sytral.tcllignemf_2_0_0.json` : tracés métro et funiculaire
- `sytral_tcl_sytral.tcllignetram_2_0_0.json` : tracés tram
- `sytral_tcl_sytral.tcllignebus_2_0_0.json` : tracés bus (garder
  `nom_type_ligne == "Régulière"`, soit 148 lignes)
