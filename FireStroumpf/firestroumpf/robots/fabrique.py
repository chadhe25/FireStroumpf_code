"""FabriqueRobot : patron Fabrique, instancie la sous-classe de Robot d'un profil."""
from __future__ import annotations

from typing import Dict, Type

from .profil import ProfilRobot
from .robot import Robot
from .robot_chenilles import RobotChenilles
from .robot_pattes import RobotPattes
from .robot_roues import RobotRoues
from .types import TypeRobot


class FabriqueRobot:
    """Crée le robot correspondant au type du profil."""

    _CLASSES: Dict[TypeRobot, Type[Robot]] = {
        TypeRobot.CHENILLES: RobotChenilles,
        TypeRobot.PATTES: RobotPattes,
        TypeRobot.ROUES: RobotRoues,
    }

    def creer(self, p: ProfilRobot) -> Robot:
        p.valider()
        return self._CLASSES[p.type](p)
