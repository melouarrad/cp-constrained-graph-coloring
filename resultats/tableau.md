# Tableau principal

Généré par `python3 analyse.py`. CP-SAT : 60 s max par essai, 8 workers. Temps médian en secondes ; « prouvé » = nombre de seeds où l'optimum est prouvé.

## Sans contrainte

« Départ » = CP-SAT part de la solution DSATUR. χ : valeur connue (DIMACS) ou prouvée ici (TCL, en italique).

| Instance | n | m | Densité | χ | DSATUR | CP-SAT sans départ | prouvé | temps | CP-SAT avec départ | prouvé | temps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| myciel3 | 11 | 20 | 0,36 | 4 | 4 | 4 | 3/3 | 0,03 | 4 | 3/3 | 0,03 |
| myciel4 | 23 | 71 | 0,28 | 5 | 5 | 5 | 3/3 | 0,06 | 5 | 3/3 | 0,06 |
| myciel5 | 47 | 236 | 0,22 | 6 | 6 | 6 | 3/3 | 9,1 | 6 | 3/3 | 5,5 |
| myciel6 | 95 | 755 | 0,17 | 7 | 7 | 7 | 0/3 | 60,0 | 7 | 0/3 | 60,0 |
| myciel7 | 191 | 2360 | 0,13 | 8 | 8 | 8 | 0/3 | 60,0 | 8 | 0/3 | 60,1 |
| queen5_5 | 25 | 160 | 0,53 | 5 | 5 | 5 | 3/3 | 0,06 | 5 | 3/3 | 0,01 |
| queen6_6 | 36 | 290 | 0,46 | 7 | 9 | 7 | 3/3 | 0,15 | 7 | 3/3 | 0,14 |
| queen7_7 | 49 | 476 | 0,40 | 7 | 11 | 7 | 3/3 | 0,68 | 7 | 3/3 | 0,82 |
| queen8_8 | 64 | 728 | 0,36 | 9 | 12 | 9 | 0/3 | 60,0 | 9 à 10 | 0/3 | 60,0 |
| huck | 74 | 301 | 0,11 | 11 | 11 | 11 | 3/3 | 0,22 | 11 | 3/3 | 0,16 |
| jean | 80 | 254 | 0,08 | 10 | 10 | 10 | 3/3 | 0,18 | 10 | 3/3 | 0,13 |
| david | 87 | 406 | 0,11 | 11 | 11 | 11 | 3/3 | 0,17 | 11 | 3/3 | 0,16 |
| anna | 138 | 493 | 0,05 | 11 | 11 | 11 | 3/3 | 0,30 | 11 | 3/3 | 0,22 |
| le450_5a | 450 | 5714 | 0,06 | 5 | 10 | 5 à 9 | 2/3 | 48,3 | 5 | 3/3 | 27,6 |
| le450_15a | 450 | 8168 | 0,08 | 15 | 17 | 15 à 16 | 2/3 | 33,7 | 15 à 16 | 1/3 | 60,1 |
| DSJC125.1 | 125 | 736 | 0,09 | 5 | 6 | 5 | 3/3 | 0,75 | 5 | 3/3 | 0,58 |
| DSJC125.5 | 125 | 3891 | 0,50 | 17 | 22 | 19 à 20 | 0/3 | 60,1 | 20 | 0/3 | 60,1 |
| DSJC250.5 | 250 | 15668 | 0,50 | 28 | 37 | aucune | 0/3 | 60,2 | 36 | 0/3 | 60,2 |
| tcl_complet | 161 | 1738 | 0,13 | *18* | 18 | – | – | – | 18 | 3/3 | 1,6 |

## Coût des contraintes sur le TCL complet

CP-SAT part toujours de la solution DSATUR.

| Contrainte | DSATUR | CP-SAT | Borne inférieure | prouvé | temps |
|---|---:|---:|---:|---:|---:|
| Sans contrainte | 18 | 18 | 18 | 3/3 | 1,6 |
| Distance-2 | 80 | 80 | 70 | 0/3 | 60,0 |
| Métros différents | 18 | 18 | 18 | 3/3 | 1,6 |
| Max 9 lignes par couleur | 19 | 18 | 18 | 3/3 | 2,8 |
| Métros différents + distance-2 | 80 | 80 | 70 | 0/3 | 60,0 |
