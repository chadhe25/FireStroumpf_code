"""Position : coordonnées d'une case de la carte."""
from __future__ import annotations

import math
from dataclasses import dataclass

SQRT2 = math.sqrt(2.0)


@dataclass(frozen=True, order=True)
class Position:
    """Coordonnées entières (x vers la droite, y vers le bas) d'une case."""

    x: int
    y: int

    def __iter__(self):
        yield self.x
        yield self.y

    def distanceOctile(self, autre: "Position") -> float:
        """Longueur du plus court chemin à 8 directions sur une grille vide.

        Les déplacements orthogonaux comptent 1, les diagonaux racine de 2.
        """
        dx = abs(self.x - autre.x)
        dy = abs(self.y - autre.y)
        return (max(dx, dy) - min(dx, dy)) + SQRT2 * min(dx, dy)

    def distanceChebyshev(self, autre: "Position") -> int:
        """Nombre minimal de pas à 8 directions entre les deux cases."""
        return max(abs(self.x - autre.x), abs(self.y - autre.y))

    def __str__(self) -> str:
        return f"({self.x},{self.y})"
