"""Énumération du cycle de vie d'une simulation."""
from enum import Enum


class EtatSimulation(Enum):
    """États de la machine « MaE Simulateur »."""

    CONFIGURATION = "Configuration"
    EN_COURS = "En cours"
    EN_PAUSE = "En pause"
    TERMINEE = "Terminée"
