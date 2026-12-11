"""Case : une cellule de la grille du terrain."""
from __future__ import annotations

from .position import Position

DIFFICULTE_MAX = 255
"""Niveau de gris d'une case infranchissable (obstacle : lac, rocher, mur...)."""


class Case:
    """Case de la carte.

    ``difficulte`` est le niveau de gris (0..255) lu dans l'image : 0 désigne
    un terrain dégagé, les valeurs croissantes un terrain de plus en plus
    difficile, et 255 un obstacle infranchissable.
    """

    __slots__ = ("_position", "_difficulte")

    def __init__(self, position: Position, difficulte: int):
        self._position = position
        self._difficulte = int(difficulte)

    @property
    def position(self) -> Position:
        return self._position

    @property
    def difficulte(self) -> int:
        return self._difficulte

    @property
    def difficulteNormalisee(self) -> float:
        """Difficulté ramenée à l'intervalle [0, 1]."""
        return self._difficulte / DIFFICULTE_MAX

    def estFranchissable(self) -> bool:
        return self._difficulte < DIFFICULTE_MAX

    def __repr__(self) -> str:
        return f"Case({self._position}, difficulte={self._difficulte})"
