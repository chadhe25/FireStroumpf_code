"""Paquetage ``affectation`` : manager, protocole d'offres et stratégies de répartition."""
from .manager import Manager
from .offre import Offre
from .strategie import StrategieAffectation
from .strategie_plus_proche import StrategiePlusProche

__all__ = ["Manager", "Offre", "StrategieAffectation", "StrategiePlusProche"]
