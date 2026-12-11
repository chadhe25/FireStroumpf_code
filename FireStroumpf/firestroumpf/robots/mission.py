"""Mission : lien entre un robot et l'incendie qu'il doit éteindre."""
from __future__ import annotations

from ..carte.incendie import Incendie
from ..chemin.chemin import Chemin


class Mission:
    """Incendie ciblé, chemin calculé pour l'atteindre et tick d'attribution."""

    def __init__(self, incendie: Incendie, chemin: Chemin, tickAttribution: int = 0):
        self._incendie = incendie
        self._chemin = chemin
        self._tickAttribution = tickAttribution

    @property
    def incendie(self) -> Incendie:
        return self._incendie

    @property
    def chemin(self) -> Chemin:
        return self._chemin

    @property
    def tickAttribution(self) -> int:
        return self._tickAttribution

    def estTerminee(self) -> bool:
        """La mission est terminée dès que l'incendie ciblé est éteint."""
        return self._incendie.estEteint()

    def __repr__(self) -> str:
        return f"Mission({self._incendie.nom}, tick={self._tickAttribution})"
