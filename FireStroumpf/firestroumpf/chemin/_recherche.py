"""Recherche de plus court chemin partagée par A* et Dijkstra (usage interne)."""
from __future__ import annotations

import heapq
import itertools
from typing import Callable, Dict, Optional, Set, Tuple

from ..carte.carte import Carte
from ..carte.position import SQRT2, Position
from ..erreurs import ErreurPlacement
from .chemin import Chemin

Heuristique = Callable[[Position], float]


def rechercher(carte: Carte, depart: Position, but: Position, robot,
               heuristique: Optional[Heuristique] = None,
               adjacent: bool = False) -> Optional[Chemin]:
    """Plus court chemin de ``depart`` à ``but`` pour ``robot``.

    Le coût d'un pas est ``robot.coutTerrain(case d'arrivée)`` (multiplié par
    racine de 2 en diagonale). Sans heuristique, la recherche est celle de
    Dijkstra ; avec une heuristique admissible, c'est A*. Si ``adjacent`` est
    vrai, la recherche s'arrête dès qu'une case adjacente à ``but`` est
    atteinte (cas d'un incendie, que le robot éteint depuis une case voisine).
    Renvoie ``None`` si aucun chemin n'existe.
    """
    if not carte.contient(depart):
        raise ErreurPlacement(f"Position de départ {depart} hors de la carte.")
    if not carte.contient(but):
        raise ErreurPlacement(f"Destination {but} hors de la carte.")

    def atteint(p: Position) -> bool:
        return carte.estAdjacente(p, but) if adjacent else p == but

    h = heuristique or (lambda _p: 0.0)
    if atteint(depart):
        return Chemin([depart], [])

    compteur = itertools.count()          # départage déterministe des égalités
    g: Dict[Position, float] = {depart: 0.0}
    parent: Dict[Position, Position] = {}
    cout_pas: Dict[Position, float] = {}
    ouvert = [(h(depart), next(compteur), depart)]
    ferme: Set[Position] = set()

    while ouvert:
        _, _, p = heapq.heappop(ouvert)
        if p in ferme:
            continue
        if atteint(p):
            return _reconstruire(depart, p, parent, cout_pas)
        ferme.add(p)
        for case in carte.voisins(p):
            q = case.position
            if q in ferme:
                continue
            pas = robot.coutTerrain(case)
            if q.x != p.x and q.y != p.y:
                pas *= SQRT2
            nouveau = g[p] + pas
            if nouveau < g.get(q, float("inf")):
                g[q] = nouveau
                parent[q] = p
                cout_pas[q] = pas
                heapq.heappush(ouvert, (nouveau + h(q), next(compteur), q))
    return None


def _reconstruire(depart: Position, arrivee: Position, parent: Dict[Position, Position],
                  cout_pas: Dict[Position, float]) -> Chemin:
    cases = [arrivee]
    couts = []
    courant = arrivee
    while courant != depart:
        couts.append(cout_pas[courant])
        courant = parent[courant]
        cases.append(courant)
    cases.reverse()
    couts.reverse()
    return Chemin(cases, couts)
