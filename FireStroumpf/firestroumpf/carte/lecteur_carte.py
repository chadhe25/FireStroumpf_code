"""LecteurCarte : lit l'image (carte fournie par le drone) et construit la Carte."""
from __future__ import annotations

import os
from array import array
from typing import List

from ..erreurs import ErreurCarte
from .carte import Carte

TAILLE_MAX_PAR_DEFAUT = 150
"""Plus grand côté (en cases) d'une carte ; les images plus grandes sont réduites."""


class LecteurCarte:
    """Convertit une image en niveaux de gris en :class:`Carte`.

    Le niveau de gris de chaque pixel représente la difficulté du terrain
    (0 = dégagé, 255 = infranchissable). Formats lus : tout format géré par
    Pillow (PNG, JPEG, BMP, GIF...) ; sans Pillow, seul le format PGM
    (P2 ou P5) est accepté.

    Les images dont le plus grand côté dépasse ``tailleMax`` sont réduites par
    blocs entiers : la difficulté est la moyenne du bloc et tout bloc contenant
    un obstacle reste un obstacle (un mur fin ne « disparaît » pas).
    """

    def lire(self, fichier: str, inverser: bool = False,
             tailleMax: int = TAILLE_MAX_PAR_DEFAUT) -> Carte:
        if not fichier or not os.path.isfile(fichier):
            raise ErreurCarte(f"Fichier introuvable : {fichier!r}")
        try:
            largeur, hauteur, octets = self._lire_pixels(fichier, tailleMax)
        except ErreurCarte:
            raise
        except Exception as exc:  # image corrompue, format inconnu...
            raise ErreurCarte(
                f"Fichier illisible ou format non supporté : {os.path.basename(fichier)} ({exc})"
            ) from exc
        if inverser:
            octets = bytes(255 - v for v in octets)
        niveaux: List[List[int]] = [
            list(octets[y * largeur:(y + 1) * largeur]) for y in range(hauteur)
        ]
        return Carte(niveaux)

    # ------------------------------------------------------------------ interne
    def _lire_pixels(self, fichier: str, tailleMax: int):
        try:
            from PIL import Image
        except ImportError:  # repli sans Pillow : PGM uniquement
            return self._lire_pgm(fichier, tailleMax)
        with Image.open(fichier) as image:
            image = image.convert("L")
            largeur, hauteur = image.size
            if not tailleMax or max(largeur, hauteur) <= tailleMax:
                return largeur, hauteur, image.tobytes()
            facteur = _facteur_reduction(largeur, hauteur, tailleMax)
            moyenne = image.reduce(facteur)
            # fraction de pixels « obstacle » de chaque bloc (flottants : rien n'est arrondi à 0)
            obstacles = image.point(lambda v: 255 if v == 255 else 0).convert("F").reduce(facteur)
            fraction = array("f", obstacles.tobytes())
            octets = bytes(255 if f > 0 else min(m, 254)
                           for m, f in zip(moyenne.tobytes(), fraction))
            return moyenne.width, moyenne.height, octets

    def _lire_pgm(self, fichier: str, tailleMax: int):
        with open(fichier, "rb") as f:
            contenu = f.read()
        jetons: List[bytes] = []
        i = 0
        while len(jetons) < 4 and i < len(contenu):
            if contenu[i:i + 1] == b"#":
                while i < len(contenu) and contenu[i:i + 1] != b"\n":
                    i += 1
            elif contenu[i:i + 1].isspace():
                i += 1
            else:
                debut = i
                while i < len(contenu) and not contenu[i:i + 1].isspace():
                    i += 1
                jetons.append(contenu[debut:i])
        if len(jetons) < 4 or jetons[0] not in (b"P2", b"P5"):
            raise ErreurCarte("Format non supporté sans Pillow (installer Pillow ou fournir un PGM).")
        largeur, hauteur, maxi = int(jetons[1]), int(jetons[2]), int(jetons[3])
        corps = contenu[i + 1:]
        if jetons[0] == b"P5":
            valeurs = list(corps[:largeur * hauteur])
        else:
            valeurs = [int(t) for t in corps.split()][:largeur * hauteur]
        if len(valeurs) != largeur * hauteur:
            raise ErreurCarte("Fichier PGM tronqué.")
        if maxi != 255:
            valeurs = [round(v * 255 / maxi) for v in valeurs]
        if tailleMax and max(largeur, hauteur) > tailleMax:
            largeur, hauteur, valeurs = _reduire(valeurs, largeur, hauteur, tailleMax)
        return largeur, hauteur, bytes(valeurs)


def _facteur_reduction(largeur: int, hauteur: int, tailleMax: int) -> int:
    """Plus petit entier ``f`` tel que la carte réduite (blocs de f x f pixels) tienne dans ``tailleMax``."""
    return -(-max(largeur, hauteur) // tailleMax)


def _reduire(valeurs: List[int], largeur: int, hauteur: int, tailleMax: int):
    """Réduction par blocs de ``f`` x ``f`` pixels (implémentation sans Pillow).

    Chaque pixel appartient à un seul bloc. La case réduite prend la moyenne de
    son bloc, sauf si celui-ci contient un obstacle (255) : elle devient alors
    un obstacle. Un mur ou une rivière fins ne disparaissent donc jamais à la
    réduction : aucun faux passage n'est créé.
    """
    f = _facteur_reduction(largeur, hauteur, tailleMax)
    nl, nh = -(-largeur // f), -(-hauteur // f)
    resultat: List[int] = []
    for by in range(nh):
        lignes = range(by * f, min(hauteur, (by + 1) * f))
        for bx in range(nl):
            bloc = [valeurs[j * largeur + i] for j in lignes
                    for i in range(bx * f, min(largeur, (bx + 1) * f))]
            resultat.append(255 if 255 in bloc else min(254, (sum(bloc) + len(bloc) // 2) // len(bloc)))
    return nl, nh, resultat
