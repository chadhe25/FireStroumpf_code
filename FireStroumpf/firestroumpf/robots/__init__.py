"""Paquetage ``robots`` : robots pompiers, profils, missions et fabrique."""
from .fabrique import FabriqueRobot
from .mission import Mission
from .profil import ICONES, ProfilRobot
from .robot import Robot
from .robot_chenilles import RobotChenilles
from .robot_pattes import RobotPattes
from .robot_roues import RobotRoues
from .types import EtatRobot, TypeRobot

__all__ = ["EtatRobot", "FabriqueRobot", "ICONES", "Mission", "ProfilRobot", "Robot",
           "RobotChenilles", "RobotPattes", "RobotRoues", "TypeRobot"]
