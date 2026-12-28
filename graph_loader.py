"""Chargement des instances (JSON ou DIMACS) au format commun.

Une instance est un dict : n_nodes, edges (sommets numérotés à partir de 0,
i < j, sans doublon), priority_subset, max_per_color (entier ou None).
"""
import json
from pathlib import Path


def normalize(data):
    n = data["n_nodes"]
    edges = set()
    for i, j in data["edges"]:
        if not (0 <= i < n and 0 <= j < n):
            raise ValueError(f"Arête hors limites : ({i}, {j})")
        if i == j:
            raise ValueError(f"Boucle sur le sommet {i}")
        edges.add((min(i, j), max(i, j)))
    subset = data.get("priority_subset", [])
    if any(not 0 <= v < n for v in subset):
        raise ValueError("priority_subset contient un sommet inconnu")
    return {**data, "edges": sorted(edges), "priority_subset": subset,
            "max_per_color": data.get("max_per_color")}


def load_json(path):
    return normalize(json.loads(Path(path).read_text(encoding="utf-8")))


def load_dimacs(path):
    """Format DIMACS .col : 'p edge N M' puis des lignes 'e u v' (dès 1)."""
    n, edges = None, []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if not parts or parts[0] == "c":
            continue
        if parts[0] == "p":
            n = int(parts[2])
        elif parts[0] == "e":
            edges.append((int(parts[1]) - 1, int(parts[2]) - 1))
    if n is None:
        raise ValueError("Ligne 'p edge' absente")
    return normalize({"n_nodes": n, "edges": edges})


def load_instance(path):
    return load_dimacs(path) if str(path).endswith(".col") else load_json(path)
