"""Incendie : un feu à éteindre."""
from __future__ import annotations

from ..erreurs import ErreurPlacement
from .position import Position

_EPSILON = 1e-9


class Incendie:
    """Feu positionné sur une case.

    ``intensite`` est la quantité d'eau nécessaire pour l'éteindre : plus le
    feu est puissant, plus les robots doivent verser d'eau (donc de ticks).
    """

    def __init__(self, position: Position, intensite: float, numero: int = 0):
        if intensite <= 0:
            raise ErreurPlacement("L'intensité d'un incendie doit être strictement positive.")
        self._position = position
        self._intensiteInitiale = float(intensite)
        self._intensite = float(intensite)
        self._numero = numero

    @property
    def position(self) -> Position:
        return self._position

    @property
    def intensite(self) -> float:
        return self._intensite

    @property
    def intensiteInitiale(self) -> float:
        return self._intensiteInitiale

    @property
    def numero(self) -> int:
        return self._numero

    @property
    def nom(self) -> str:
        return f"f{self._numero}" if self._numero else "f?"

    def recevoirEau(self, quantite: float) -> None:
        """Diminue l'intensité de la quantité d'eau reçue (jamais en dessous de 0)."""
        if quantite < 0:
            raise ValueError("La quantité d'eau doit être positive.")
        self._intensite = max(0.0, self._intensite - quantite)

    def estEteint(self) -> bool:
        return self._intensite <= _EPSILON

    def reinitialiser(self) -> None:
        """Rend au feu son intensité de départ (réinitialisation du scénario)."""
        self._intensite = self._intensiteInitiale

    def __repr__(self) -> str:
        return f"Incendie({self.nom}, {self._position}, intensite={self._intensite:.1f})"
