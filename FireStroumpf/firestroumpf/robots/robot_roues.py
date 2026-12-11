"""RobotRoues : rapide sur terrain facile ; pénalisé en terrain difficile."""
from __future__ import annotations

from ..carte.case import Case
from .robot import Robot
from .types import TypeRobot


class RobotRoues(Robot):
    """Robot à roues : le plus rapide en plaine, mais le terrain difficile le pénalise fortement."""

    TYPE = TypeRobot.ROUES
    PENALITE_TERRAIN = 6.0

    def coutTerrain(self, c: Case) -> float:
        return (1.0 + self.PENALITE_TERRAIN * c.difficulteNormalisee) / self._vitesseMoyenne
