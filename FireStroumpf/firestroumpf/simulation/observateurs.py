"""Interfaces du patron Observateur (découplage moteur / interface)."""
from __future__ import annotations

from abc import ABC, abstractmethod


class ObservateurHorloge(ABC):
    """Tout objet cadencé par l'horloge."""

    @abstractmethod
    def onTick(self) -> None:
        """Appelé à chaque tick de l'horloge."""


class ObservateurSimulation(ABC):
    """Tout objet informé de l'évolution de la simulation (typiquement l'IHM)."""

    @abstractmethod
    def actualiser(self) -> None:
        """L'état de la simulation a changé : rafraîchir l'affichage."""

    @abstractmethod
    def afficherFin(self) -> None:
        """La simulation est terminée : afficher le bilan."""
