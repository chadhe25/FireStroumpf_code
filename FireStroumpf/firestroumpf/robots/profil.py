"""ProfilRobot : description saisie par l'utilisateur pour créer un robot."""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..erreurs import ErreurProfil
from .types import TypeRobot

ICONES = ("cercle", "carre", "triangle", "losange")
"""Icônes dessinées par la vue ; un chemin vers une image GIF/PNG est aussi accepté."""

# Valeurs proposées par défaut (vitesse en cases/tick, eau et puissance en unités d'eau).
_DEFAUTS = {
    TypeRobot.CHENILLES: dict(vitesseMoyenne=1.0, capaciteEau=200.0, puissanceExtinction=8.0,
                              icone="carre"),
    TypeRobot.PATTES: dict(vitesseMoyenne=1.2, capaciteEau=60.0, puissanceExtinction=5.0,
                           icone="triangle"),
    TypeRobot.ROUES: dict(vitesseMoyenne=2.0, capaciteEau=100.0, puissanceExtinction=6.0,
                          icone="cercle"),
}


@dataclass
class ProfilRobot:
    """Profil d'un robot : nom, type, vitesse moyenne, réservoir, puissance, icône.

    * ``vitesseMoyenne`` : cases parcourues par tick sur terrain dégagé ;
    * ``capaciteEau`` : volume du réservoir (en unités d'eau) ;
    * ``puissanceExtinction`` : eau versée sur le feu à chaque tick.
    """

    nom: str
    type: TypeRobot
    vitesseMoyenne: float
    capaciteEau: float
    puissanceExtinction: float
    icone: str = "cercle"

    @classmethod
    def parDefaut(cls, type: TypeRobot, nom: str = "") -> "ProfilRobot":
        return cls(nom=nom, type=type, **_DEFAUTS[type])

    def valider(self) -> None:
        """Lève :class:`ErreurProfil` si un champ est manquant ou invalide (UC05)."""
        if not isinstance(self.nom, str) or not self.nom.strip():
            raise ErreurProfil("Le nom du robot est obligatoire.")
        if not isinstance(self.type, TypeRobot):
            raise ErreurProfil("Le type du robot est obligatoire.")
        for libelle, valeur in (("La vitesse moyenne", self.vitesseMoyenne),
                                ("La capacité du réservoir", self.capaciteEau),
                                ("La puissance d'extinction", self.puissanceExtinction)):
            if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) \
                    or math.isnan(valeur) or math.isinf(valeur):
                raise ErreurProfil(f"{libelle} doit être un nombre.")
            if valeur <= 0:
                raise ErreurProfil(f"{libelle} doit être strictement positive.")
        if not isinstance(self.icone, str) or not self.icone.strip():
            raise ErreurProfil("L'icône du robot est obligatoire.")

    def versDict(self) -> dict:
        return {"nom": self.nom, "type": self.type.name, "vitesseMoyenne": self.vitesseMoyenne,
                "capaciteEau": self.capaciteEau, "puissanceExtinction": self.puissanceExtinction,
                "icone": self.icone}

    @classmethod
    def depuisDict(cls, donnees: dict) -> "ProfilRobot":
        try:
            profil = cls(nom=donnees["nom"], type=TypeRobot.depuisTexte(donnees["type"]),
                         vitesseMoyenne=donnees["vitesseMoyenne"],
                         capaciteEau=donnees["capaciteEau"],
                         puissanceExtinction=donnees["puissanceExtinction"],
                         icone=donnees.get("icone", "cercle"))
        except KeyError as exc:
            raise ErreurProfil(f"Champ manquant dans le profil : {exc.args[0]}") from exc
        profil.valider()
        return profil
