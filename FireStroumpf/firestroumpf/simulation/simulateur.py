"""Simulateur : façade du moteur de simulation."""
from __future__ import annotations

import logging
import threading
from typing import Dict, List, Optional, Tuple

from ..affectation.manager import Manager
from ..affectation.strategie import StrategieAffectation
from ..carte.base import Base
from ..carte.carte import Carte
from ..carte.incendie import Incendie
from ..carte.lecteur_carte import LecteurCarte
from ..carte.position import Position
from ..chemin.algorithme import AlgorithmeChemin
from ..chemin.astar import AStar
from ..erreurs import ErreurEtat, ErreurPlacement
from ..robots.fabrique import FabriqueRobot
from ..robots.profil import ProfilRobot
from ..robots.robot import Robot
from .etat import EtatSimulation
from .horloge import Horloge
from .observateurs import ObservateurHorloge, ObservateurSimulation

journal = logging.getLogger("firestroumpf.simulation")

FREQUENCE_BASE = 4.0
"""Ticks par seconde à la vitesse x1 ; accelerer(k) la multiplie par k."""

FIN_TOUS_FEUX_ETEINTS = "tous les feux sont éteints"
FIN_ARRET_UTILISATEUR = "arrêt demandé"
FIN_TICK_MAX = "nombre maximal de ticks atteint"


class Simulateur(ObservateurHorloge):
    """Moteur de simulation, cadencé par une :class:`Horloge`.

    À chaque tick : le manager est sollicité pour attribuer les feux, puis
    chaque robot évolue selon sa machine à états. Le cycle de vie suit la
    machine « MaE Simulateur » ::

        CONFIGURATION --lancer--> EN_COURS <--mettreEnPause / reprendre--> EN_PAUSE
        EN_COURS --tick [aucun feu actif] ou arreter--> TERMINEE
        EN_PAUSE --arreter--> TERMINEE
        TERMINEE / EN_PAUSE --reinitialiser--> CONFIGURATION

    Les interfaces s'abonnent comme :class:`ObservateurSimulation` ; le moteur
    ignore tout de leur nature (patron Observateur).
    """

    def __init__(self, horloge: Optional[Horloge] = None,
                 algorithme: Optional[AlgorithmeChemin] = None,
                 strategie: Optional[StrategieAffectation] = None,
                 tickMax: Optional[int] = None):
        self._horloge = horloge if horloge is not None else Horloge(FREQUENCE_BASE)
        self._horloge.abonner(self)
        self._algorithme = algorithme or AStar()
        self._manager = Manager(self, strategie)
        self._fabrique = FabriqueRobot()
        self._tickMax = tickMax
        self._verrou = threading.RLock()
        self._observateurs: List[ObservateurSimulation] = []
        self._etat = EtatSimulation.CONFIGURATION
        self._numeroTick = 0
        self._facteur = 1.0
        self._carte: Optional[Carte] = None
        self._fichierCarte: Optional[str] = None
        self._inverser = False
        self._base: Optional[Base] = None
        self._robots: List[Robot] = []
        self._incendies: List[Incendie] = []
        self._raisonFin: Optional[str] = None
        self._horloge.setFrequence(FREQUENCE_BASE)

    # ------------------------------------------------------------------ accesseurs
    @property
    def etat(self) -> EtatSimulation:
        return self._etat

    @property
    def numeroTick(self) -> int:
        return self._numeroTick

    @property
    def carte(self) -> Optional[Carte]:
        return self._carte

    @property
    def fichierCarte(self) -> Optional[str]:
        return self._fichierCarte

    @property
    def inverser(self) -> bool:
        return self._inverser

    @property
    def base(self) -> Optional[Base]:
        return self._base

    @property
    def robots(self) -> Tuple[Robot, ...]:
        return tuple(self._robots)

    @property
    def incendies(self) -> Tuple[Incendie, ...]:
        return tuple(self._incendies)

    @property
    def horloge(self) -> Horloge:
        return self._horloge

    @property
    def manager(self) -> Manager:
        return self._manager

    @property
    def algorithme(self) -> AlgorithmeChemin:
        return self._algorithme

    @property
    def facteurVitesse(self) -> float:
        return self._facteur

    @property
    def raisonFin(self) -> Optional[str]:
        return self._raisonFin

    # ------------------------------------------------------------------ observateurs
    def abonner(self, o: ObservateurSimulation) -> None:
        if o not in self._observateurs:
            self._observateurs.append(o)

    def desabonner(self, o: ObservateurSimulation) -> None:
        if o in self._observateurs:
            self._observateurs.remove(o)

    # ------------------------------------------------------------------ préparation (UC02-UC05)
    def chargerCarte(self, fichier: str, inverser: bool = False) -> None:
        """UC02 : lit l'image et crée la carte. Efface le placement précédent."""
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="charger une carte")
            carte = LecteurCarte().lire(fichier, inverser=inverser)   # peut lever ErreurCarte
            self._carte = carte
            self._fichierCarte = fichier
            self._inverser = inverser
            self._base = None
            self._robots.clear()
            self._incendies.clear()
            journal.info("carte chargée : %s (%dx%d)", fichier, carte.largeur, carte.hauteur)
            self._actualiser()

    def positionnerBase(self, p: Position) -> None:
        """UC03 : place la base unique (les robots déjà créés la rejoignent)."""
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="placer la base")
            carte = self._exiger_carte()
            if not carte.contient(p):
                raise ErreurPlacement(f"La position {p} est en dehors de la carte.")
            if not carte.getCase(p).estFranchissable():
                raise ErreurPlacement(f"Placement refusé : la case {p} est infranchissable.")
            if any(f.position == p for f in self._incendies):
                raise ErreurPlacement(f"Placement refusé : la case {p} porte déjà un incendie.")
            self._base = Base(p)
            for robot in self._robots:
                robot.rattacher(self._base, carte, self._algorithme)
            self._actualiser()

    def ajouterRobot(self, profil: ProfilRobot) -> Robot:
        """UC03/UC05 : crée un robot à la base à partir de son profil."""
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="ajouter un robot")
            carte = self._exiger_carte()
            if self._base is None:
                raise ErreurEtat("Placez d'abord la base : les robots y sont créés.")
            robot = self._fabrique.creer(profil)       # peut lever ErreurProfil
            robot.rattacher(self._base, carte, self._algorithme)
            self._robots.append(robot)
            self._actualiser()
            return robot

    def supprimerRobot(self, robot: Robot) -> None:
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="supprimer un robot")
            if robot in self._robots:
                self._robots.remove(robot)
                self._actualiser()

    def ajouterIncendie(self, p: Position, intensite: float) -> Incendie:
        """UC04 : place un incendie d'intensité donnée."""
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="placer un incendie")
            carte = self._exiger_carte()
            if not carte.contient(p):
                raise ErreurPlacement(f"La position {p} est en dehors de la carte.")
            if self._base is not None and self._base.position == p:
                raise ErreurPlacement(f"Placement refusé : la case {p} est occupée par la base.")
            if any(f.position == p for f in self._incendies):
                raise ErreurPlacement(f"Placement refusé : la case {p} porte déjà un incendie.")
            feu = Incendie(p, intensite, numero=self._prochain_numero_incendie())
            self._incendies.append(feu)
            self._actualiser()
            return feu

    def supprimerIncendie(self, p: Position) -> None:
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="supprimer un incendie")
            avant = len(self._incendies)
            self._incendies = [f for f in self._incendies if f.position != p]
            if len(self._incendies) != avant:
                self._actualiser()

    def setAlgorithme(self, algorithme: AlgorithmeChemin) -> None:
        """Change l'algorithme de plus court chemin de tous les robots."""
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="changer d'algorithme")
            self._algorithme = algorithme
            for robot in self._robots:
                robot.setAlgorithme(algorithme)
            self._actualiser()

    # ------------------------------------------------------------------ exécution (UC01, UC06-UC08)
    def lancer(self) -> None:
        """UC01 : démarre la simulation si le scénario est complet."""
        with self._verrou:
            self._exiger(EtatSimulation.CONFIGURATION, operation="lancer la simulation")
            manque = []
            if self._carte is None:
                manque.append("une carte")
            if self._base is None:
                manque.append("la base")
            if not self._robots:
                manque.append("au moins un robot")
            if not self._incendies:
                manque.append("au moins un incendie")
            if manque:
                raise ErreurEtat("Scénario incomplet : il manque " + ", ".join(manque) + ".")
            self._numeroTick = 0
            self._raisonFin = None
            self._etat = EtatSimulation.EN_COURS
            self._horloge.setFrequence(FREQUENCE_BASE * self._facteur)
            self._horloge.demarrer()
            journal.info("simulation lancée")
            self._actualiser()

    def mettreEnPause(self) -> None:
        """UC06 : fige la simulation."""
        with self._verrou:
            self._exiger(EtatSimulation.EN_COURS, operation="mettre en pause")
            self._horloge.arreter()
            self._etat = EtatSimulation.EN_PAUSE
            self._actualiser()

    def reprendre(self) -> None:
        with self._verrou:
            self._exiger(EtatSimulation.EN_PAUSE, operation="reprendre")
            self._etat = EtatSimulation.EN_COURS
            self._horloge.demarrer()
            self._actualiser()

    def arreter(self) -> None:
        """UC06 : arrête définitivement la simulation (bilan affiché)."""
        with self._verrou:
            self._exiger(EtatSimulation.EN_COURS, EtatSimulation.EN_PAUSE, operation="arrêter")
            self._terminer(FIN_ARRET_UTILISATEUR)

    def reinitialiser(self) -> None:
        """UC08 : restaure le scénario initial (robots à la base, feux à leur intensité de départ)."""
        with self._verrou:
            if self._etat == EtatSimulation.CONFIGURATION:
                return
            self._horloge.arreter()
            for robot in self._robots:
                robot.rattacher(self._base, self._carte, self._algorithme)
                robot.distanceParcourue = 0
                robot.eauVersee = 0.0
                robot.missionsAcceptees = 0
            for feu in self._incendies:
                feu.reinitialiser()
            self._numeroTick = 0
            self._raisonFin = None
            self._etat = EtatSimulation.CONFIGURATION
            journal.info("simulation réinitialisée")
            self._actualiser()

    def accelerer(self, facteur: float) -> None:
        """UC07 : multiplie la fréquence de l'horloge (x1, x2, x4, x8...)."""
        if not facteur > 0:
            raise ValueError("Le facteur d'accélération doit être strictement positif.")
        with self._verrou:
            self._facteur = float(facteur)
            self._horloge.setFrequence(FREQUENCE_BASE * self._facteur)
            self._actualiser()

    # ------------------------------------------------------------------ cycle
    def onTick(self) -> None:
        """Un tick : le manager attribue les feux, puis les robots évoluent."""
        with self._verrou:
            if self._etat != EtatSimulation.EN_COURS:
                return
            self._numeroTick += 1
            self._manager.affecterIncendies()
            for robot in self._robots:
                robot.onTick()
            if self.estTerminee():
                self._terminer(FIN_TOUS_FEUX_ETEINTS)
            elif self._tickMax is not None and self._numeroTick >= self._tickMax:
                self._terminer(FIN_TICK_MAX)
            else:
                self._actualiser()

    def estTerminee(self) -> bool:
        """Vrai quand tous les incendies sont éteints."""
        return bool(self._incendies) and all(f.estEteint() for f in self._incendies)

    def bilan(self) -> Dict[str, object]:
        """Synthèse de la simulation (affichée à la fin)."""
        with self._verrou:
            return {
                "ticks": self._numeroTick,
                "raison": self._raisonFin,
                "incendies": len(self._incendies),
                "incendiesEteints": sum(1 for f in self._incendies if f.estEteint()),
                "robots": [
                    {"nom": r.nom, "type": r.type.name, "missions": r.missionsAcceptees,
                     "eauVersee": round(r.eauVersee, 1), "casesParcourues": r.distanceParcourue}
                    for r in self._robots],
            }

    # ------------------------------------------------------------------ interne
    def _terminer(self, raison: str) -> None:
        self._horloge.arreter()
        self._etat = EtatSimulation.TERMINEE
        self._raisonFin = raison
        journal.info("simulation terminée au tick %d : %s", self._numeroTick, raison)
        self._actualiser()
        for observateur in list(self._observateurs):
            try:
                observateur.afficherFin()
            except Exception:
                journal.exception("Erreur dans un observateur (afficherFin)")

    def _actualiser(self) -> None:
        for observateur in list(self._observateurs):
            try:
                observateur.actualiser()
            except Exception:
                journal.exception("Erreur dans un observateur (actualiser)")

    def _exiger(self, *etats: EtatSimulation, operation: str) -> None:
        if self._etat not in etats:
            attendus = " ou ".join(e.value.lower() for e in etats)
            raise ErreurEtat(f"Impossible de {operation} : la simulation est "
                             f"{self._etat.value.lower()} (état requis : {attendus}).")

    def _exiger_carte(self) -> Carte:
        if self._carte is None:
            raise ErreurEtat("Chargez d'abord une carte.")
        return self._carte

    def _prochain_numero_incendie(self) -> int:
        return max((f.numero for f in self._incendies), default=0) + 1
