"""Dijkstra : plus court chemin sans heuristique."""
from __future__ import annotations

from typing import Optional

from ..carte.carte import Carte
from ..carte.position import Position
from ._recherche import rechercher
from .algorithme import AlgorithmeChemin
from .chemin import Chemin


class Dijkstra(AlgorithmeChemin):
    """Algorithme de Dijkstra : explore par coût croissant depuis le départ."""

    nom = "Dijkstra"

    def plusCourtChemin(self, c: Carte, de: Position, vers: Position, r,
                        adjacent: bool = False) -> Optional[Chemin]:
        return rechercher(c, de, vers, r, heuristique=None, adjacent=adjacent)
