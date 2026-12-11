"""StrategiePlusProche : pour chaque incendie, le robot libre le plus proche."""
from __future__ import annotations

import random
from typing import Dict, List, Sequence, Set

from ..carte.incendie import Incendie
from .offre import Offre
from .strategie import StrategieAffectation


class StrategiePlusProche(StrategieAffectation):
    """Affecte à chaque incendie le robot libre le plus proche.

    Algorithme glouton : les offres sont triées par distance croissante, puis
    retenues tant que le robot est encore libre et que l'incendie n'a pas
    atteint ``robotsParIncendie`` robots *dans ce tour*. Cela garantit qu'un
    robot qui est le plus proche de deux incendies n'est affecté qu'à celui
    pour lequel il est le plus utile, l'autre incendie choisissant alors son
    meilleur robot restant.

    Plusieurs robots peuvent être affectés au même incendie : soit au même
    tour (``robotsParIncendie`` > 1), soit aux tours suivants (renfort, car le
    protocole est rejoué à chaque tick). En cas d'égalité des distances, le
    choix est arbitraire mais reproductible (générateur initialisé par ``graine``).
    """

    nom = "Robot le plus proche"

    def __init__(self, robotsParIncendie: int = 1, graine: int = 0):
        if robotsParIncendie < 1:
            raise ValueError("robotsParIncendie doit être >= 1")
        self._robotsParIncendie = robotsParIncendie
        self._rng = random.Random(graine)

    def affecter(self, feux: Sequence[Incendie], offres: Sequence[Offre]) -> List[Offre]:
        # clé de tri : distance, puis tirage aléatoire pour départager les égalités
        classees = sorted(offres, key=lambda o: (round(o.distance, 9), self._rng.random()))
        robots_pris: Set[int] = set()
        par_feu: Dict[int, int] = {}
        retenues: List[Offre] = []
        for offre in classees:
            if id(offre.robot) in robots_pris:
                continue
            if par_feu.get(id(offre.incendie), 0) >= self._robotsParIncendie:
                continue
            robots_pris.add(id(offre.robot))
            par_feu[id(offre.incendie)] = par_feu.get(id(offre.incendie), 0) + 1
            retenues.append(offre)
        ordre = {id(f): i for i, f in enumerate(feux)}
        retenues.sort(key=lambda o: ordre.get(id(o.incendie), len(ordre)))
        return retenues
