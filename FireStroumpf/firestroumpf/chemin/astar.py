"""AStar : plus court chemin guidé par une heuristique."""
from __future__ import annotations

from typing import Optional

from ..carte.carte import Carte
from ..carte.position import SQRT2, Position
from ._recherche import rechercher
from .algorithme import AlgorithmeChemin
from .chemin import Chemin


class AStar(AlgorithmeChemin):
    """Algorithme A* avec la distance octile comme heuristique.

    L'heuristique est multipliée par le coût minimal d'un pas du robot, ce
    qui la rend admissible et cohérente : A* renvoie donc un chemin de même
    coût que Dijkstra, en explorant moins de cases.
    """

    nom = "A*"

    def heuristique(self, a: Position, b: Position, coutMin: float = 1.0) -> float:
        return a.distanceOctile(b) * coutMin

    def plusCourtChemin(self, c: Carte, de: Position, vers: Position, r,
                        adjacent: bool = False) -> Optional[Chemin]:
        cout_min = r.coutMinimal()
        marge = SQRT2 if adjacent else 0.0   # on s'arrête une case avant le but

        def h(p: Position) -> float:
            return max(0.0, self.heuristique(p, vers, cout_min) - marge * cout_min)

        return rechercher(c, de, vers, r, heuristique=h, adjacent=adjacent)
