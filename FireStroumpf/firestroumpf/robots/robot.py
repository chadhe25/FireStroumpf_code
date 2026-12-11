"""Robot : pompier élémentaire dont le comportement suit la machine à états « MaE Robot »."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections import OrderedDict
from typing import Optional

from ..carte.base import Base
from ..carte.carte import Carte
from ..carte.case import Case
from ..carte.incendie import Incendie
from ..carte.position import Position
from ..chemin.algorithme import AlgorithmeChemin
from ..chemin.chemin import Chemin
from ..erreurs import ErreurEtat
from .mission import Mission
from .profil import ProfilRobot
from .types import EtatRobot, TypeRobot

journal = logging.getLogger("firestroumpf.robots")

_TAILLE_CACHE = 512


class Robot(ABC):
    """Robot pompier abstrait ; les sous-classes définissent le coût du terrain.

    Machine à états (voir le modèle UML, paquetage « Modèle d'analyse ») ::

        Disponible { AU_REPOS, EN_RETOUR }   -- accepte les propositions
        Occupé     { EN_ROUTE, EN_EXTINCTION } -- les refuse

    * ``AU_REPOS --accepterMission--> EN_ROUTE`` (si le réservoir n'est pas vide)
    * ``EN_RETOUR --accepterMission--> EN_ROUTE``
    * ``EN_ROUTE --tick [adjacent à l'incendie]--> EN_EXTINCTION``
    * ``Occupé --tick [incendie éteint ou réservoir vide]--> EN_RETOUR``
    * ``EN_RETOUR --tick [position = base]--> AU_REPOS`` (le réservoir est rempli)
    """

    TYPE: TypeRobot  # renseigné par les sous-classes

    def __init__(self, profil: ProfilRobot):
        profil.valider()
        self._profil = profil
        self._nom = profil.nom.strip()
        self._vitesseMoyenne = float(profil.vitesseMoyenne)
        self._capaciteEau = float(profil.capaciteEau)
        self._niveauEau = float(profil.capaciteEau)
        self._puissanceExtinction = float(profil.puissanceExtinction)
        self._icone = profil.icone
        self._position = Position(0, 0)
        self._etat = EtatRobot.AU_REPOS
        self._mission: Optional[Mission] = None
        self._chemin: Optional[Chemin] = None
        self._progres = 0.0
        self._base: Optional[Base] = None
        self._carte: Optional[Carte] = None
        self._algorithme: Optional[AlgorithmeChemin] = None
        self._cache: "OrderedDict[tuple, Optional[tuple]]" = OrderedDict()
        # statistiques pour le bilan
        self.distanceParcourue = 0
        self.eauVersee = 0.0
        self.missionsAcceptees = 0

    # --------------------------------------------------------------- accesseurs
    @property
    def nom(self) -> str:
        return self._nom

    @property
    def type(self) -> TypeRobot:
        return self.TYPE

    @property
    def profil(self) -> ProfilRobot:
        return self._profil

    @property
    def position(self) -> Position:
        return self._position

    @property
    def etat(self) -> EtatRobot:
        return self._etat

    @property
    def vitesseMoyenne(self) -> float:
        return self._vitesseMoyenne

    @property
    def capaciteEau(self) -> float:
        return self._capaciteEau

    @property
    def niveauEau(self) -> float:
        return self._niveauEau

    @property
    def puissanceExtinction(self) -> float:
        return self._puissanceExtinction

    @property
    def icone(self) -> str:
        return self._icone

    @property
    def mission(self) -> Optional[Mission]:
        return self._mission

    @property
    def chemin(self) -> Optional[Chemin]:
        """Chemin en cours de parcours (pour le tracé), ou ``None``."""
        return self._chemin

    # --------------------------------------------------------------- rattachement
    def rattacher(self, base: Base, carte: Carte, algorithme: AlgorithmeChemin) -> None:
        """Place le robot à la base, réservoir plein, au repos (état initial)."""
        self._base = base
        self._carte = carte
        self._algorithme = algorithme
        self._cache.clear()
        self._position = base.position
        self._etat = EtatRobot.AU_REPOS
        self._mission = None
        self._chemin = None
        self._progres = 0.0
        self.remplirReservoir()

    def setAlgorithme(self, algorithme: AlgorithmeChemin) -> None:
        self._algorithme = algorithme
        self._cache.clear()

    # --------------------------------------------------------------- terrain
    @abstractmethod
    def coutTerrain(self, c: Case) -> float:
        """Nombre de ticks nécessaires pour entrer dans la case ``c``."""

    def coutMinimal(self) -> float:
        """Coût d'un pas sur terrain dégagé (borne inférieure pour l'heuristique A*)."""
        return self.coutTerrain(Case(Position(0, 0), 0))

    # --------------------------------------------------------------- protocole
    def estDisponible(self) -> bool:
        """Vrai si le robot accepte les propositions : disponible et réservoir non vide."""
        return (self._etat in (EtatRobot.AU_REPOS, EtatRobot.EN_RETOUR)
                and self._niveauEau > 0)

    def recevoirProposition(self, f: Incendie):
        """Réponse à la proposition du manager : une :class:`Offre`, ou ``None`` (refus).

        Un robot occupé (en route ou en extinction) refuse. Les autres calculent
        leur plus court chemin jusqu'à une case adjacente à l'incendie.
        """
        from ..affectation.offre import Offre  # import tardif : évite un cycle

        if not self.estDisponible():
            return None
        chemin = self.calculerChemin(f.position, adjacent=True)
        if chemin is None:
            return None
        return Offre(self, f, chemin)

    def accepterMission(self, m: Mission) -> None:
        """Transition vers EN_ROUTE : le robot suit le chemin de la mission."""
        if not self.estDisponible():
            raise ErreurEtat(f"Le robot {self._nom} ne peut pas accepter de mission "
                             f"(état {self._etat.value}, eau {self._niveauEau:.0f}).")
        self._mission = m
        self.missionsAcceptees += 1
        self._suivre(m.chemin)
        self._changer_etat(EtatRobot.EN_ROUTE)

    def calculerChemin(self, cible: Position, adjacent: bool = False) -> Optional[Chemin]:
        """Plus court chemin de la position courante à ``cible`` (A* ou Dijkstra)."""
        if self._carte is None or self._algorithme is None:
            raise ErreurEtat(f"Le robot {self._nom} n'est pas rattaché à une carte.")
        cle = (self._position, cible, adjacent)
        if cle in self._cache:
            memo = self._cache[cle]
        else:
            chemin = self._algorithme.plusCourtChemin(
                self._carte, self._position, cible, self, adjacent=adjacent)
            memo = None if chemin is None else (chemin.cases, chemin.couts)
            self._cache[cle] = memo
            if len(self._cache) > _TAILLE_CACHE:
                self._cache.popitem(last=False)
        if memo is None:
            return None
        return Chemin(memo[0], memo[1])     # copie neuve : le cache n'est jamais consommé

    # --------------------------------------------------------------- évolution
    def onTick(self) -> None:
        """Fait évoluer le robot d'un tick selon son état."""
        if self._etat == EtatRobot.EN_ROUTE:
            if self._mission_finie_ou_reservoir_vide():
                self._rentrer()
                return
            self.avancer()
            if self._adjacent_a_incendie():
                self._changer_etat(EtatRobot.EN_EXTINCTION)
        elif self._etat == EtatRobot.EN_EXTINCTION:
            self.eteindre()
            if self._mission_finie_ou_reservoir_vide():
                self._rentrer()
        elif self._etat == EtatRobot.EN_RETOUR:
            self.avancer()
            if self._base is not None and self._position == self._base.position:
                self._chemin = None
                self._changer_etat(EtatRobot.AU_REPOS)
                self.remplirReservoir()

    def avancer(self) -> None:
        """Suit le chemin : chaque tick apporte une unité de temps de déplacement.

        Une case est franchie quand le temps accumulé couvre son coût ; un robot
        rapide ou sur terrain facile peut donc franchir plusieurs cases par tick.
        """
        if self._chemin is None or self._chemin.estFini():
            return
        self._progres += 1.0
        while not self._chemin.estFini() and self._progres >= self._chemin.coutProchaineCase() - 1e-9:
            self._progres -= self._chemin.coutProchaineCase()
            self._position = self._chemin.consommer()
            self.distanceParcourue += 1
        if self._chemin.estFini():
            self._progres = 0.0

    def eteindre(self) -> None:
        """Verse sur l'incendie ciblé l'eau nécessaire, dans la limite de la puissance
        d'extinction (par tick) et du contenu du réservoir : pas de gaspillage."""
        if self._mission is None:
            return
        quantite = min(self._puissanceExtinction, self._niveauEau,
                       self._mission.incendie.intensite)
        if quantite <= 0:
            return
        self._mission.incendie.recevoirEau(quantite)
        self._niveauEau -= quantite
        self.eauVersee += quantite

    def remplirReservoir(self) -> None:
        """Remplit le réservoir à la base (systématique au retour)."""
        if self._base is not None:
            self._base.ravitailler(self)
        else:
            self.recharger(float("inf"))

    def recharger(self, quantite: float) -> float:
        """Ajoute de l'eau dans la limite de la capacité ; renvoie la quantité ajoutée."""
        ajout = max(0.0, min(quantite, self._capaciteEau - self._niveauEau))
        self._niveauEau += ajout
        return ajout

    # --------------------------------------------------------------- interne
    def _suivre(self, chemin: Chemin) -> None:
        self._chemin = chemin
        self._progres = 0.0

    def _changer_etat(self, nouvel: EtatRobot) -> None:
        if nouvel is not self._etat:
            journal.debug("%s : %s -> %s", self._nom, self._etat.name, nouvel.name)
            self._etat = nouvel

    def _mission_finie_ou_reservoir_vide(self) -> bool:
        return self._mission is None or self._mission.estTerminee() or self._niveauEau <= 0

    def _adjacent_a_incendie(self) -> bool:
        return (self._mission is not None and self._carte is not None
                and self._carte.estAdjacente(self._position, self._mission.incendie.position))

    def _rentrer(self) -> None:
        """Occupé -> EN_RETOUR : calcule le chemin vers la base (calculerChemin(base))."""
        self._mission = None
        chemin = self.calculerChemin(self._base.position) if self._base else None
        self._suivre(chemin if chemin is not None else Chemin([self._position], []))
        self._changer_etat(EtatRobot.EN_RETOUR)

    def __repr__(self) -> str:
        return (f"{type(self).__name__}({self._nom!r}, {self._etat.name}, pos={self._position}, "
                f"eau={self._niveauEau:.0f}/{self._capaciteEau:.0f})")
