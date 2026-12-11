"""Horloges : produisent des ticks réguliers dont la fréquence est modifiable."""
from __future__ import annotations

import logging
import threading
import time
from typing import List

from .observateurs import ObservateurHorloge

journal = logging.getLogger("firestroumpf.horloge")


class Horloge:
    """Horloge temps réel : un thread émet ``frequence`` ticks par seconde.

    Les observateurs sont appelés depuis le thread de l'horloge. Pour une
    interface graphique, utiliser plutôt ``HorlogeTk`` (paquetage ``ihm``),
    qui s'exécute dans la boucle d'événements de Tkinter.
    """

    FREQUENCE_PAR_DEFAUT = 2.0

    def __init__(self, frequence: float = FREQUENCE_PAR_DEFAUT):
        self._observateurs: List[ObservateurHorloge] = []
        self._frequence = 0.0
        self.setFrequence(frequence)
        self._active = False
        self._arret = threading.Event()
        self._thread = None

    # ------------------------------------------------------------------ API UML
    @property
    def frequence(self) -> float:
        return self._frequence

    @property
    def active(self) -> bool:
        return self._active

    def setFrequence(self, f: float) -> None:
        if not f > 0:
            raise ValueError("La fréquence de l'horloge doit être strictement positive.")
        self._frequence = float(f)

    def abonner(self, o: ObservateurHorloge) -> None:
        if o not in self._observateurs:
            self._observateurs.append(o)

    def demarrer(self) -> None:
        if self._active:
            return
        self._active = True
        self._arret.clear()
        self._thread = threading.Thread(target=self._boucle, name="horloge", daemon=True)
        self._thread.start()

    def arreter(self) -> None:
        self._active = False
        self._arret.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None

    # ------------------------------------------------------------------ interne
    def _emettre(self) -> None:
        for observateur in list(self._observateurs):
            try:
                observateur.onTick()
            except Exception:  # un observateur défaillant ne doit pas tuer l'horloge
                journal.exception("Erreur dans un observateur de l'horloge")

    def _boucle(self) -> None:
        prochain = time.monotonic()
        while self._active and not self._arret.is_set():
            prochain += 1.0 / self._frequence
            self._emettre()
            delai = prochain - time.monotonic()
            if delai > 0:
                self._arret.wait(delai)
            else:                      # en retard : on ne rattrape pas les ticks perdus
                prochain = time.monotonic()


class HorlogeManuelle(Horloge):
    """Horloge déterministe sans thread : les ticks sont émis à la demande.

    Utilisée par les tests et par le mode console pour simuler « à pleine
    vitesse » sans attendre.
    """

    def demarrer(self) -> None:
        self._active = True

    def arreter(self) -> None:
        self._active = False

    def avancer(self, nombre: int = 1) -> int:
        """Émet jusqu'à ``nombre`` ticks tant que l'horloge est active ; renvoie le nombre émis."""
        emis = 0
        for _ in range(nombre):
            if not self._active:
                break
            self._emettre()
            emis += 1
        return emis
