"""RobotChenilles : passe les terrains difficiles ; grand réservoir, vitesse faible."""
from __future__ import annotations

from ..carte.case import Case
from .robot import Robot
from .types import TypeRobot


class RobotChenilles(Robot):
    """Robot à chenilles : le terrain difficile le ralentit très peu."""

    TYPE = TypeRobot.CHENILLES
    PENALITE_TERRAIN = 0.6

    def coutTerrain(self, c: Case) -> float:
        return (1.0 + self.PENALITE_TERRAIN * c.difficulteNormalisee) / self._vitesseMoyenne
