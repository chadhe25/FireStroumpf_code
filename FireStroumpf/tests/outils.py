"""Fabriques partagées par les tests."""
import importlib.util
import os
import tempfile
import unittest

from firestroumpf.carte import Carte, Position
from firestroumpf.robots import FabriqueRobot, ProfilRobot, TypeRobot
from firestroumpf.simulation import HorlogeManuelle, Simulateur

PILLOW = importlib.util.find_spec("PIL") is not None
sans_pillow = unittest.skipUnless(PILLOW, "Pillow requis (cartes PNG du dépôt)")

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENARIOS = os.path.join(RACINE, "data", "scenarios")


def carte_plate(largeur=20, hauteur=10, niveau=0):
    return Carte([[niveau] * largeur for _ in range(hauteur)])


def ecrire_pgm(niveaux, chemin):
    """Écrit une image PGM binaire (lisible avec ou sans Pillow)."""
    hauteur, largeur = len(niveaux), len(niveaux[0])
    with open(chemin, "wb") as f:
        f.write(f"P5\n{largeur} {hauteur}\n255\n".encode())
        f.write(bytes(v for ligne in niveaux for v in ligne))


def dossier_temporaire(testcase):
    d = tempfile.TemporaryDirectory()
    testcase.addCleanup(d.cleanup)
    return d.name


def profil(type=TypeRobot.ROUES, nom="r", vitesse=1.0, eau=100.0, puissance=10.0):
    return ProfilRobot(nom=nom, type=type, vitesseMoyenne=vitesse, capaciteEau=eau,
                       puissanceExtinction=puissance, icone="cercle")


def simulateur_plat(testcase, largeur=20, hauteur=10, niveau=0, **kw):
    """Simulateur à horloge manuelle chargé avec une carte plate (fichier PGM temporaire)."""
    d = dossier_temporaire(testcase)
    fichier = os.path.join(d, "carte.pgm")
    ecrire_pgm([[niveau] * largeur for _ in range(hauteur)], fichier)
    sim = Simulateur(horloge=HorlogeManuelle(), **kw)
    sim.chargerCarte(fichier)
    return sim


def robot_rattache(sim_ou_carte, base=Position(0, 0), type=TypeRobot.ROUES, **kw):
    """Robot isolé rattaché à une base et à une carte (sans simulateur)."""
    from firestroumpf.carte import Base
    from firestroumpf.chemin import AStar
    robot = FabriqueRobot().creer(profil(type=type, **kw))
    robot.rattacher(Base(base), sim_ou_carte, AStar())
    return robot
