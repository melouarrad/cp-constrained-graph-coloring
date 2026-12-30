# Coloration du réseau TCL (CP-SAT)

## Résultats et conclusions

**Le réseau TCL complet (161 lignes, 1 738 correspondances) se colorie avec
18 couleurs, et ce minimum est prouvé en moins de 2 s.**

![Réseau TCL colorié avec 18 couleurs](cartes/carte_reelle.png)

CP-SAT est lancé avec 8 workers et 60 s maximum par essai. Tous les chiffres
sont dans [resultats/tableau.md](resultats/tableau.md).

### Combien coûte chaque contrainte ?

Seule la distance-2 (deux lignes qui en croisent une même troisième doivent
être différentes) coûte des couleurs : 80 au lieu de 18. Imposer des métros tous
différents, ou au plus 9 lignes par couleur, n'ajoute aucune couleur. Les
minimums sont tous prouvés.

Pour la distance-2, la preuve vient d'une clique : 80 lignes doivent toutes être
différentes entre elles. Sans cette information, CP-SAT s'arrêtait à « au moins
70 » après 60 s ; avec elle (option `--clique`), il conclut en 2 s environ.

![Couleurs et temps selon la contrainte](cartes/contraintes.png)

### Combien de conflits avec moins de couleurs ?

Avec 12 couleurs, il reste 25 conflits, soit 1,4 % des correspondances. Leur
nombre augmente ensuite vite : 58 avec 9 couleurs, 140 avec 6. Ce sont les
meilleures solutions de 3 seeds, pas des minimums prouvés pour 16 couleurs ou
moins.

Les 3 seeds trouvent le même résultat jusqu'à 16 couleurs, puis s'écartent : de
25 à 32 conflits avec 12 couleurs. En 60 s, CP-SAT ne trouve donc pas toujours
aussi bien, et de meilleures solutions existent peut-être.

![Conflits selon le nombre de couleurs](cartes/conflits_k.png)

### CP-SAT fait-il mieux que DSATUR ?

Pas sur le TCL sans contrainte : DSATUR trouve déjà 18 couleurs, et CP-SAT
apporte la preuve que c'est le minimum. Sur les 18 graphes DIMACS, CP-SAT partant
de DSATUR utilise moins de couleurs que lui sur 8 graphes, et autant sur les 10
autres. Il prouve l'optimum sur 12 ou 13 graphes selon le seed.

Avec la clique en plus, il le prouve sur 13 graphes avec chacun des 3 seeds : le
gain est `le450_15a`, prouvé 3 fois sur 3 au lieu d'une. Les 5 autres graphes
restent non prouvés en 60 s : leur plus grande clique trouvée est plus petite que
χ (2 contre 7 pour `myciel6`, 8 contre 9 pour `queen8_8`), donc elle ne suffit pas
à conclure.

La taille ne suffit pas à prévoir la difficulté : `le450_5a` (450 sommets) est
résolu, alors que `queen8_8` (64 sommets) n'est pas prouvé en 60 s. Sur
`DSJC250.5`, dense, CP-SAT reste à 36 couleurs pour un minimum connu de 28, et ne
trouve aucune solution s'il ne part pas de DSATUR.

![Résultats DIMACS, sans et avec départ DSATUR](cartes/benchmark.png)

### Et les couleurs officielles ?

| | Couleurs | Conflits |
|---|---:|---:|
| Couleurs officielles TCL | 35 | 26 |
| CP-SAT, sans conflit | 18 | 0 |
| CP-SAT, 12 couleurs (meilleur de 3 seeds) | 12 | 25 |

Les couleurs officielles viennent du champ `couleur_hex` des tracés TCL (détail
dans [resultats/couleurs_officielles.md](resultats/couleurs_officielles.md)). Leurs
26 conflits concernent tous au moins un bus. La comparaison a ses limites : le
modèle ignore ce qui compte aussi pour un vrai réseau, comme garder des couleurs
connues du public ou des teintes faciles à distinguer.

### Limites

- Une seule machine, et 60 s par essai : plus de temps pourrait améliorer les
  résultats non prouvés.
- 3 seeds seulement par configuration.
- Les correspondances dépendent du regroupement des quais en stations (voir
  « Construire les instances »).
- Le plus grand graphe testé a 450 sommets.

## Lancer

    pip install -r requirements.txt
    python model_cp_sat.py                            # instance TCL jouet
    python model_cp_sat.py donnees/tcl_complet.json   # réseau TCL réel (voir plus bas)
    python model_cp_sat.py instances/myciel3.col      # instance DIMACS

## Carte du réseau réel

    python carte_reelle.py                         # donnees/tcl_complet.json
    python carte_reelle.py donnees/tcl_jour.json -o cartes/carte_jour.png

Utilise les tracés de `donnees/` (voir plus bas) et écrit
`cartes/carte_reelle.png` : réseau entier, zoom sur le centre, et liste des
lignes de chaque couleur.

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

    python tout_tester.py                       # tableau, resultats/jouet.csv, cartes
    python model_cp_sat.py --min-gap 60         # teintes proches interdites

## Benchmark

    python3 benchmark.py                          # toutes les DIMACS, 60 s max chacune
    python3 benchmark.py myciel5 queen8_8 --temps 300
    python3 benchmark.py --sans-symetrie -o resultats/dimacs/resultats_dimacs_sans_sym.csv
    python3 benchmark.py --dsatur -o resultats/dimacs/resultats_dimacs_dsatur.csv
    python3 benchmark.py --dsatur --clique -o resultats/dimacs/resultats_dimacs_clique.csv
    python3 benchmark.py donnees/tcl_complet.json --dsatur --clique --seeds 0 1 2 \
        --configs propre distance2 all-different max-per-color=10 k=12

Une instance est un nom DIMACS ou un fichier `.json` / `.col`. Configurations :
`propre`, `distance2`, `all-different`, `max-per-color=N`, `min-gap=X`, `k=N`,
combinables avec `+` (`distance2+max-per-color=10`).

Chaque essai donne une ligne de CSV, vérifiée par `check_coloring` et
`check_options`. Un essai déjà présent dans le CSV (mêmes instance,
configuration, seed, limite, workers et options) n'est pas relancé : relancer la
même commande reprend un run interrompu. Pour tout refaire, choisir une autre
sortie avec `-o`. Sortie par défaut : `resultats/dimacs/resultats_dimacs.csv`
pour les DIMACS sans option, sinon `resultats/benchmark.csv`.

Résultats TCL : `resultats/tcl_contraintes.csv` (coût des contraintes) et
`resultats/tcl_k.csv` (conflits selon K).

Verdicts sur les DIMACS sans contrainte, d'après `instances/chi.csv` :
« chi prouvé » (optimal), « chi atteint » (sans preuve d'optimalité), « chi + n »
(n couleurs de trop). Avec `k=N`, `borne_inf` est un nombre de conflits.
Autre option : `--workers` (8 par défaut).

`--clique` (aussi dans `model_cp_sat.py`) cherche d'abord un grand groupe de
sommets devant tous être différents. Sa taille est une borne inférieure du nombre
de couleurs, et ses sommets passent en premier dans la cassure de symétrie. Le
temps de recherche est compris dans `temps_s`. Avec `k=N`, la clique donne un
nombre minimal de conflits.

`--dsatur` (aussi dans `model_cp_sat.py`) calcule d'abord une coloration
gloutonne, qui limite le nombre de couleurs du modèle et sert de solution de
départ. Incompatible avec `--k` et `--min-gap`.

    python graphique_benchmark.py                # cartes/benchmark.png, sans et avec DSATUR
    python3 analyse.py                           # voir ci-dessous

`analyse.py` lit les CSV de `resultats/` et écrit `cartes/contraintes.png` (coût
des contraintes), `cartes/conflits_k.png` (conflits selon K) et le tableau
principal, [resultats/tableau.md](resultats/tableau.md). Si les données TCL sont
dans `donnees/`, il recalcule aussi
[resultats/couleurs_officielles.md](resultats/couleurs_officielles.md).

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
