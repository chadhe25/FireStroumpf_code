"""Énumérations du paquetage robots."""
from __future__ import annotations

from enum import Enum

from ..erreurs import ErreurProfil


class EtatRobot(Enum):
    """États feuilles de la machine à états « MaE Robot »."""

    AU_REPOS = "Au repos"
    EN_ROUTE = "En route"
    EN_EXTINCTION = "En extinction"
    EN_RETOUR = "En retour"


class TypeRobot(Enum):
    """Types de robots pompiers (mode de déplacement)."""

    CHENILLES = "Chenilles"
    PATTES = "Pattes"
    ROUES = "Roues"

    @classmethod
    def depuisTexte(cls, texte: str) -> "TypeRobot":
        """Convertit « chenilles », « CHENILLES »... en :class:`TypeRobot`."""
        clef = str(texte).strip().upper()
        for t in cls:
            if clef in (t.name, t.value.upper()):
                return t
        valides = ", ".join(t.name for t in cls)
        raise ErreurProfil(f"Type de robot inconnu : {texte!r} (valeurs possibles : {valides})")
