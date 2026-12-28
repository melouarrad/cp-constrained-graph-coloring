# Coloration du réseau TCL (CP-SAT)

## Lancer

    pip install -r requirements.txt
    python model_cp_sat.py                            # instance TCL jouet
    python model_cp_sat.py donnees/tcl_complet.json   # réseau TCL réel (voir plus bas)
    python model_cp_sat.py chemin/vers/myciel3.col    # instance DIMACS (à télécharger)

## Format commun des instances (JSON)

| Champ | Contenu |
|---|---|
| `n_nodes` | nombre de sommets |
| `edges` | liste de paires `[i, j]`, sommets numérotés à partir de 0 |
| `priority_subset` | sommets devant avoir des couleurs distinctes |
| `max_per_color` | entier, ou `null` si pas de limite |

Champs facultatifs : `node_names`, `node_modes` (MET, FUN, TRA ou BUS),
`edge_stations` (justification des arêtes).

## Instance jouet

Sommets : métros A à D, funiculaires F1 et F2, trams T1 à T7.
Arête : les deux lignes ont une station ou une correspondance commune.
Saisie à la main, puis recoupée avec les points d'arrêt TCL : ses 35 arêtes
sont identiques à celles de `donnees/tcl_metro_tram.json` (l'arête A-T6, à
Gratte-Ciel, manquait au départ). Les données TCL ne contiennent que T1 à T7.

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

- `sytral_tcl_sytral.tclarret.json` : points d'arrêt (quais), avec le champ
  `desserte` qui liste les lignes de chaque quai
- `sytral_tcl_sytral.tcllignemf_2_0_0.json` : tracés métro et funiculaire
- `sytral_tcl_sytral.tcllignetram_2_0_0.json` : tracés tram
- `sytral_tcl_sytral.tcllignebus_2_0_0.json` : tracés bus (garder
  `nom_type_ligne == "Régulière"`, soit 148 lignes)

### Construire les instances

    python arrets_vers_json.py                    # donnees/tcl_metro_tram.json
    python arrets_vers_json.py --comparer tcl_jouet.json
    python arrets_vers_json.py --bus              # donnees/tcl_complet.json
    python arrets_vers_json.py --bus --exclure PL1,PL2,PL3,PL4 -o donnees/tcl_jour.json

Choix de modélisation :

- une station regroupe les quais de même nom à moins de 400 m
  (`--rayon-nom`), plus les alias écrits dans le script (Part-Dieu V.Merle
  et Part-Dieu Villette, à 370 m) ; `--rayon` regroupe en plus les quais
  proches quel que soit leur nom (désactivé par défaut) ;
- lignes gardées : métro, funiculaire, tram, et avec `--bus` les bus
  « Régulière » des tracés ; JD501 (scolaire) et BR60 (bus relais) en font
  partie ;
- `tcl_jour.json` retire les bus de nuit Pleine Lune (PL1 à PL4), absents du
  plan de jour.

| Instance | Lignes | Arêtes | Coloration propre |
|---|---|---|---|
| `tcl_metro_tram.json` | 13 | 35 | 7 couleurs (optimal) |
| `tcl_complet.json` | 161 | 1 738 | 18 couleurs (optimal, ~2 s) |
| `tcl_jour.json` | 157 | 1 556 | 18 couleurs (optimal, ~1 s) |
