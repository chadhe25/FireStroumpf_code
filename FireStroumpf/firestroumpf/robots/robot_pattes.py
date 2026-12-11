"""RobotPattes : très agile en terrain accidenté ; petit réservoir."""
from __future__ import annotations

from ..carte.case import Case
from .robot import Robot
from .types import TypeRobot


class RobotPattes(Robot):
    """Robot à pattes : quasiment insensible à la difficulté du terrain."""

    TYPE = TypeRobot.PATTES
    PENALITE_TERRAIN = 0.15

    def coutTerrain(self, c: Case) -> float:
        return (1.0 + self.PENALITE_TERRAIN * c.difficulteNormalisee) / self._vitesseMoyenne
