"""StrategieAffectation : interface du patron Stratégie de répartition."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Sequence

from ..carte.incendie import Incendie
from .offre import Offre


class StrategieAffectation(ABC):
    """Politique de répartition des robots libres aux incendies."""

    nom: str = "stratégie"

    @abstractmethod
    def affecter(self, feux: Sequence[Incendie], offres: Sequence[Offre]) -> List[Offre]:
        """Choisit, parmi les offres reçues, celles qui deviennent des missions.

        Une même offre ne peut être retenue qu'une fois et un robot ne reçoit
        qu'une mission par appel.
        """
