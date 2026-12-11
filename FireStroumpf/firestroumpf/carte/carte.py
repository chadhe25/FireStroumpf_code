"""Carte : grille du terrain construite à partir d'une image en niveaux de gris."""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

from ..erreurs import ErreurCarte, ErreurPlacement
from .case import DIFFICULTE_MAX, Case
from .position import Position

# Déplacements à 8 directions (dx, dy).
_DIRECTIONS: Tuple[Tuple[int, int], ...] = (
    (0, -1), (1, 0), (0, 1), (-1, 0),      # orthogonales
    (1, -1), (1, 1), (-1, 1), (-1, -1),    # diagonales
)


class Carte:
    """Grille rectangulaire de cases (composition 1..* Case).

    Les cases sont créées à la demande et mémorisées : une carte de plusieurs
    dizaines de milliers de cases reste légère tant qu'elle n'est pas
    entièrement explorée.
    """

    def __init__(self, niveaux: Sequence[Sequence[int]]):
        if not niveaux or not niveaux[0]:
            raise ErreurCarte("La carte est vide.")
        largeur = len(niveaux[0])
        lignes: List[List[int]] = []
        for ligne in niveaux:
            if len(ligne) != largeur:
                raise ErreurCarte("La carte n'est pas rectangulaire.")
            if any((v < 0 or v > DIFFICULTE_MAX) for v in ligne):
                raise ErreurCarte("Niveau de gris hors de l'intervalle 0..255.")
            lignes.append([int(v) for v in ligne])
        self._niveaux = lignes
        self._largeur = largeur
        self._hauteur = len(lignes)
        self._cache: Dict[Tuple[int, int], Case] = {}

    # ------------------------------------------------------------------ taille
    @property
    def largeur(self) -> int:
        return self._largeur

    @property
    def hauteur(self) -> int:
        return self._hauteur

    def octets(self) -> bytes:
        """Niveaux de gris en ligne (y puis x), utile pour l'affichage."""
        return bytes(v for ligne in self._niveaux for v in ligne)

    # ------------------------------------------------------------------ accès
    def contient(self, p: Position) -> bool:
        return 0 <= p.x < self._largeur and 0 <= p.y < self._hauteur

    def getCase(self, p: Position) -> Case:
        if not self.contient(p):
            raise ErreurPlacement(f"La position {p} est en dehors de la carte.")
        cle = (p.x, p.y)
        case = self._cache.get(cle)
        if case is None:
            case = Case(p, self._niveaux[p.y][p.x])
            self._cache[cle] = case
        return case

    def _franchissable(self, x: int, y: int) -> bool:
        return 0 <= x < self._largeur and 0 <= y < self._hauteur \
            and self._niveaux[y][x] < DIFFICULTE_MAX

    def voisins(self, p: Position) -> List[Case]:
        """Cases franchissables atteignables en un pas depuis ``p``.

        Les déplacements diagonaux sont interdits lorsqu'ils « coupent le
        coin » d'un obstacle (l'une des deux cases orthogonales est bloquée).
        """
        resultat: List[Case] = []
        for dx, dy in _DIRECTIONS:
            x, y = p.x + dx, p.y + dy
            if not self._franchissable(x, y):
                continue
            if dx and dy and not (self._franchissable(p.x + dx, p.y)
                                  and self._franchissable(p.x, p.y + dy)):
                continue
            resultat.append(self.getCase(Position(x, y)))
        return resultat

    def estAdjacente(self, a: Position, b: Position) -> bool:
        """Vrai si les deux cases sont distinctes et voisines (8 directions)."""
        return a != b and a.distanceChebyshev(b) == 1

    def __repr__(self) -> str:
        return f"Carte({self._largeur}x{self._hauteur})"
