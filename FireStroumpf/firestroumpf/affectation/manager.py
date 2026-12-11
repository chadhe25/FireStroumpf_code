"""Manager : centralise la décision d'affectation des incendies aux robots."""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, List, Optional

from ..carte.incendie import Incendie
from ..robots.mission import Mission
from ..robots.types import EtatRobot
from .offre import Offre
from .strategie import StrategieAffectation
from .strategie_plus_proche import StrategiePlusProche

if TYPE_CHECKING:  # pragma: no cover
    from ..simulation.simulateur import Simulateur

protocole = logging.getLogger("firestroumpf.protocole")
"""Trace du dialogue manager <-> robots (niveau INFO) : reproduit le diagramme de séquence."""


class Manager:
    """Objet décisionnel unique. Protocole joué à chaque tick :

    1. le manager **propose** aux robots les incendies à éteindre ;
    2. les robots occupés **refusent**, les autres **renvoient** la distance de
       leur plus court chemin ;
    3. le manager applique sa **stratégie** de répartition puis fait **accepter**
       la mission aux robots choisis.
    """

    def __init__(self, simulateur: "Simulateur", strategie: Optional[StrategieAffectation] = None):
        self._simulateur = simulateur
        self._strategie = strategie or StrategiePlusProche()

    @property
    def strategie(self) -> StrategieAffectation:
        return self._strategie

    def setStrategie(self, s: StrategieAffectation) -> None:
        self._strategie = s

    # ------------------------------------------------------------------ protocole
    def affecterIncendies(self) -> List[Offre]:
        """Joue une fois le protocole ; renvoie les offres devenues missions."""
        feux = [f for f in self._simulateur.incendies
                if not f.estEteint() and not self._est_couvert(f)]
        if not feux:
            return []
        offres = self.collecterOffres(feux)
        retenues = self._strategie.affecter(feux, offres)
        for offre in retenues:
            protocole.info("manager -> %s : accepterMission(%s)", offre.robot.nom,
                           offre.incendie.nom)
            offre.robot.accepterMission(
                Mission(offre.incendie, offre.chemin, self._simulateur.numeroTick))
        return retenues

    def collecterOffres(self, feux: Optional[List[Incendie]] = None) -> List[Offre]:
        """Propose chaque incendie à chaque robot et collecte les offres reçues."""
        if feux is None:
            feux = [f for f in self._simulateur.incendies if not f.estEteint()]
        offres: List[Offre] = []
        for feu in feux:
            for robot in self._simulateur.robots:
                protocole.info("manager -> %s : recevoirProposition(%s)", robot.nom, feu.nom)
                offre = robot.recevoirProposition(feu)
                if offre is None:
                    protocole.info("%s -> manager : refus", robot.nom)
                else:
                    protocole.info("%s -> manager : offre(d=%.1f)", robot.nom, offre.distance)
                    offres.append(offre)
        return offres

    # ------------------------------------------------------------------ interne
    def _est_couvert(self, feu: Incendie) -> bool:
        """Un incendie est « couvert » si les robots déjà en mission sur lui
        transportent assez d'eau pour l'éteindre : inutile d'y envoyer du renfort."""
        eau = sum(r.niveauEau for r in self._simulateur.robots
                  if r.etat in (EtatRobot.EN_ROUTE, EtatRobot.EN_EXTINCTION)
                  and r.mission is not None and r.mission.incendie is feu)
        return eau >= feu.intensite
