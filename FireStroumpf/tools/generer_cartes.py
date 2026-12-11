"""Génère les cartes d'exemple de ``data/cartes`` (images PNG en niveaux de gris).

Convention : niveau de gris = difficulté du terrain (0 dégagé ... 254 très
difficile), 255 = obstacle infranchissable. Les cartes sont déterministes
(graine fixe) : relancer le script reproduit exactement les mêmes images.

Usage :  python tools/generer_cartes.py
"""
from __future__ import annotations

import os
import random

from PIL import Image, ImageDraw

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "cartes")


def terrain(largeur, hauteur, graine, minimum, maximum, maille=8):
    """Relief lisse : petite grille aléatoire agrandie par interpolation bicubique."""
    rng = random.Random(graine)
    petit = Image.new("L", (largeur // maille + 2, hauteur // maille + 2))
    petit.putdata([rng.randint(minimum, maximum) for _ in range(petit.width * petit.height)])
    return petit.resize((largeur + maille, hauteur + maille), Image.BICUBIC).crop((0, 0, largeur, hauteur))


def plaine():
    """80x60 : terrain facile, un lac et quelques rochers."""
    img = terrain(80, 60, graine=1, minimum=0, maximum=45)
    d = ImageDraw.Draw(img)
    d.ellipse((34, 18, 52, 34), fill=255)                      # lac
    for x, y in ((14, 12), (15, 12), (62, 44), (63, 44), (63, 45), (22, 46)):
        d.point((x, y), fill=255)                              # rochers
    d.rectangle((60, 8, 66, 10), fill=255)                     # mur
    return img


def foret():
    """100x80 : forêt (difficulté moyenne), rivière traversable par deux gués."""
    img = terrain(100, 80, graine=2, minimum=20, maximum=140)
    d = ImageDraw.Draw(img)
    d.rectangle((48, 0, 52, 79), fill=255)                     # rivière
    d.rectangle((48, 22, 52, 28), fill=60)                     # gué nord
    d.rectangle((48, 56, 52, 62), fill=80)                     # gué sud
    d.ellipse((15, 50, 30, 65), fill=255)                      # étang
    d.rectangle((70, 30, 90, 33), fill=255)                    # falaise
    return img


def montagne():
    """120x90 : relief difficile, deux crêtes infranchissables percées de cols."""
    img = terrain(120, 90, graine=3, minimum=40, maximum=210, maille=10)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 28, 119, 32), fill=255)                    # crête nord
    d.rectangle((26, 28, 34, 32), fill=70)                     # col ouest
    d.rectangle((0, 60, 119, 64), fill=255)                    # crête sud
    d.rectangle((84, 60, 92, 64), fill=90)                     # col est
    d.ellipse((50, 70, 66, 84), fill=255)                      # lac d'altitude
    return img


def main():
    os.makedirs(DOSSIER, exist_ok=True)
    for nom, fabrique in (("plaine", plaine), ("foret", foret), ("montagne", montagne)):
        chemin = os.path.join(DOSSIER, f"{nom}.png")
        fabrique().save(chemin)
        print("écrit", os.path.normpath(chemin))


if __name__ == "__main__":
    main()
