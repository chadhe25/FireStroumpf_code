"""HorlogeTk : horloge cadencée par la boucle d'événements de Tkinter."""
from __future__ import annotations

import time

from ..simulation.horloge import Horloge


class HorlogeTk(Horloge):
    """Horloge sans thread : chaque tick est planifié avec ``after``.

    Tout se passe dans le thread de l'interface, ce qui évite les accès
    concurrents à Tkinter. Le délai tient compte du temps de calcul du tick
    pour garder une cadence régulière.
    """

    def __init__(self, racine, frequence: float = Horloge.FREQUENCE_PAR_DEFAUT):
        super().__init__(frequence)
        self._racine = racine
        self._tache = None

    def demarrer(self) -> None:
        if self._active:
            return
        self._active = True
        self._planifier(1000.0 / self._frequence)

    def arreter(self) -> None:
        self._active = False
        if self._tache is not None:
            try:
                self._racine.after_cancel(self._tache)
            except Exception:       # fenêtre déjà détruite
                pass
            self._tache = None

    def _planifier(self, delai_ms: float) -> None:
        self._tache = self._racine.after(max(1, int(delai_ms)), self._pas)

    def _pas(self) -> None:
        self._tache = None
        if not self._active:
            return
        debut = time.monotonic()
        self._emettre()
        if self._active:
            ecoule_ms = (time.monotonic() - debut) * 1000.0
            self._planifier(1000.0 / self._frequence - ecoule_ms)
