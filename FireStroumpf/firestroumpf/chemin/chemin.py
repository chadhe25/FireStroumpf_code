"""Chemin : suite de cases à parcourir et coût total."""
from __future__ import annotations

from typing import List, Optional, Sequence

from ..carte.position import Position


class Chemin:
    """Suite de positions (la première est la case de départ) avec le coût de chaque pas.

    ``cout`` est la somme des coûts de tous les pas ; c'est la « distance »
    renvoyée au manager dans une offre. Le chemin mémorise sa progression :
    un robot le consomme case par case avec :meth:`consommer`.
    """

    def __init__(self, cases: Sequence[Position], couts: Optional[Sequence[float]] = None):
        if not cases:
            raise ValueError("Un chemin contient au moins une case.")
        self._cases: List[Position] = list(cases)
        if couts is None:
            couts = [1.0] * (len(self._cases) - 1)
        if len(couts) != len(self._cases) - 1:
            raise ValueError("Il faut un coût par pas (nombre de cases - 1).")
        self._couts: List[float] = [float(c) for c in couts]
        self._i = 0

    # ------------------------------------------------------------ consultation
    @property
    def cases(self) -> tuple:
        """Toutes les cases du chemin, départ compris."""
        return tuple(self._cases)

    @property
    def couts(self) -> tuple:
        """Coût de chaque pas (un de moins que le nombre de cases)."""
        return tuple(self._couts)

    @property
    def cout(self) -> float:
        """Coût total du chemin complet."""
        return sum(self._couts)

    @property
    def coutRestant(self) -> float:
        return sum(self._couts[self._i:])

    @property
    def depart(self) -> Position:
        return self._cases[0]

    @property
    def arrivee(self) -> Position:
        return self._cases[-1]

    @property
    def casesRestantes(self) -> List[Position]:
        """Cases encore à parcourir (utile pour le tracé)."""
        return self._cases[self._i + 1:]

    def __len__(self) -> int:
        return len(self._cases)

    # --------------------------------------------------------------- parcours
    def prochaineCase(self) -> Optional[Position]:
        """Prochaine case à atteindre (sans avancer), ``None`` si le chemin est fini."""
        if self.estFini():
            return None
        return self._cases[self._i + 1]

    def coutProchaineCase(self) -> float:
        """Coût (en ticks) du prochain pas."""
        if self.estFini():
            return 0.0
        return self._couts[self._i]

    def consommer(self) -> Optional[Position]:
        """Avance d'une case et renvoie la case atteinte."""
        if self.estFini():
            return None
        self._i += 1
        return self._cases[self._i]

    def estFini(self) -> bool:
        return self._i >= len(self._cases) - 1

    def __repr__(self) -> str:
        return f"Chemin({self._cases[0]}->{self._cases[-1]}, {len(self._cases) - 1} pas, cout={self.cout:.2f})"
