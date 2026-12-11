"""Offre : réponse d'un robot libre à une proposition du manager."""
from __future__ import annotations

from typing import TYPE_CHECKING

from ..carte.incendie import Incendie
from ..chemin.chemin import Chemin

if TYPE_CHECKING:  # pragma: no cover
    from ..robots.robot import Robot


class Offre:
    """Offre d'un robot pour un incendie : le chemin calculé et sa « distance »."""

    def __init__(self, robot: "Robot", incendie: Incendie, chemin: Chemin):
        self._robot = robot
        self._incendie = incendie
        self._chemin = chemin

    @property
    def robot(self) -> "Robot":
        return self._robot

    @property
    def incendie(self) -> Incendie:
        return self._incendie

    @property
    def chemin(self) -> Chemin:
        return self._chemin

    @property
    def distance(self) -> float:
        """Coût du plus court chemin (en ticks) : c'est la valeur renvoyée au manager."""
        return self._chemin.cout

    def __repr__(self) -> str:
        return f"Offre({self._robot.nom}->{self._incendie.nom}, d={self.distance:.2f})"
