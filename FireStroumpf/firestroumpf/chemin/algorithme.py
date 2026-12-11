"""AlgorithmeChemin : interface du patron Stratégie pour le calcul de trajectoire."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from ..carte.carte import Carte
from ..carte.position import Position
from .chemin import Chemin


class AlgorithmeChemin(ABC):
    """Calcule le plus court chemin d'un robot sur la carte."""

    nom: str = "algorithme"

    @abstractmethod
    def plusCourtChemin(self, c: Carte, de: Position, vers: Position, r,
                        adjacent: bool = False) -> Optional[Chemin]:
        """Plus court chemin de ``de`` à ``vers`` pour le robot ``r``.

        Avec ``adjacent=True`` (extension du modèle UML), le chemin s'arrête à
        la première case voisine de ``vers`` : c'est ce que fait un robot
        pompier qui éteint un feu depuis une case adjacente. Renvoie ``None``
        s'il n'existe aucun chemin.
        """
