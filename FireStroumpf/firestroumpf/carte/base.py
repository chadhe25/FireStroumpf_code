"""Base : point de départ unique des robots et lieu de remplissage des réservoirs."""
from __future__ import annotations

from typing import TYPE_CHECKING

from .position import Position

if TYPE_CHECKING:  # pragma: no cover
    from ..robots.robot import Robot


class Base:
    """Base unique : les robots y naissent, y reviennent et y remplissent leur réservoir."""

    def __init__(self, position: Position):
        self._position = position

    @property
    def position(self) -> Position:
        return self._position

    def ravitailler(self, r: "Robot") -> float:
        """Remplit entièrement le réservoir du robot ; renvoie la quantité ajoutée."""
        return r.recharger(float("inf"))

    def __repr__(self) -> str:
        return f"Base({self._position})"
