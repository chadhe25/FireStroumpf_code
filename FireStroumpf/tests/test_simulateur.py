import os
import threading
import time
import unittest

from firestroumpf.carte import Position
from firestroumpf.erreurs import (ErreurCarte, ErreurEtat, ErreurPlacement, ErreurProfil)
from firestroumpf.robots import EtatRobot, TypeRobot
from firestroumpf.simulation import (EtatSimulation, FREQUENCE_BASE, Horloge, HorlogeManuelle,
                                     ObservateurSimulation, Simulateur)
from firestroumpf.simulation.simulateur import FIN_ARRET_UTILISATEUR, FIN_TICK_MAX, FIN_TOUS_FEUX_ETEINTS
from tests.outils import dossier_temporaire, ecrire_pgm, profil, simulateur_plat


class Espion(ObservateurSimulation):
    def __init__(self):
        self.actualisations = 0
        self.fins = 0

    def actualiser(self):
        self.actualisations += 1

    def afficherFin(self):
        self.fins += 1


def scenario_simple(testcase, **kw):
    """Une base, un robot rapide, un petit feu proche."""
    sim = simulateur_plat(testcase, 20, 5, **kw)
    sim.positionnerBase(Position(0, 2))
    sim.ajouterRobot(profil(nom="r1", vitesse=2.0, eau=50, puissance=10))
    sim.ajouterIncendie(Position(10, 2), 20)
    return sim


def derouler(sim, maxi=500):
    while sim.etat == EtatSimulation.EN_COURS and sim.numeroTick < maxi:
        sim.horloge.avancer()


class TestPreparation(unittest.TestCase):
    def test_etat_initial(self):
        sim = Simulateur(horloge=HorlogeManuelle())
        self.assertIs(sim.etat, EtatSimulation.CONFIGURATION)
        self.assertEqual(sim.numeroTick, 0)
        self.assertIsNone(sim.carte)

    def test_charger_carte_illisible_garde_l_ancienne(self):
        sim = simulateur_plat(self)
        with self.assertRaises(ErreurCarte):
            sim.chargerCarte("n_existe_pas.png")
        self.assertIsNotNone(sim.carte)

    def test_charger_une_autre_carte_efface_le_placement(self):
        sim = scenario_simple(self)
        f = os.path.join(dossier_temporaire(self), "autre.pgm")
        ecrire_pgm([[0] * 5] * 5, f)
        sim.chargerCarte(f)
        self.assertIsNone(sim.base)
        self.assertEqual((len(sim.robots), len(sim.incendies)), (0, 0))

    def test_ordre_des_operations(self):
        sim = Simulateur(horloge=HorlogeManuelle())
        with self.assertRaises(ErreurEtat):
            sim.positionnerBase(Position(0, 0))              # pas de carte
        sim = simulateur_plat(self)
        with self.assertRaises(ErreurEtat):
            sim.ajouterRobot(profil())                        # pas de base

    def test_placements_refuses(self):
        d = dossier_temporaire(self)
        f = os.path.join(d, "c.pgm")
        ecrire_pgm([[0, 255, 0], [0, 0, 0]], f)
        sim = Simulateur(horloge=HorlogeManuelle())
        sim.chargerCarte(f)
        with self.assertRaises(ErreurPlacement):
            sim.positionnerBase(Position(1, 0))               # case infranchissable
        with self.assertRaises(ErreurPlacement):
            sim.positionnerBase(Position(9, 9))               # hors carte
        sim.positionnerBase(Position(0, 0))
        with self.assertRaises(ErreurPlacement):
            sim.ajouterIncendie(Position(0, 0), 10)           # case de la base
        sim.ajouterIncendie(Position(2, 1), 10)
        with self.assertRaises(ErreurPlacement):
            sim.ajouterIncendie(Position(2, 1), 10)           # déjà un feu
        with self.assertRaises(ErreurPlacement):
            sim.ajouterIncendie(Position(2, 0), 0)            # intensité nulle
        with self.assertRaises(ErreurPlacement):
            sim.positionnerBase(Position(2, 1))               # feu déjà présent

    def test_profil_invalide_refuse(self):
        sim = simulateur_plat(self)
        sim.positionnerBase(Position(0, 0))
        with self.assertRaises(ErreurProfil):
            sim.ajouterRobot(profil(vitesse=-2))
        self.assertEqual(len(sim.robots), 0)

    def test_deplacer_la_base_ramene_les_robots(self):
        sim = simulateur_plat(self)
        sim.positionnerBase(Position(0, 0))
        r = sim.ajouterRobot(profil())
        sim.positionnerBase(Position(5, 5))
        self.assertEqual(r.position, Position(5, 5))

    def test_numerotation_des_incendies(self):
        sim = simulateur_plat(self)
        a = sim.ajouterIncendie(Position(1, 1), 5)
        b = sim.ajouterIncendie(Position(2, 2), 5)
        self.assertEqual((a.nom, b.nom), ("f1", "f2"))
        sim.supprimerIncendie(Position(1, 1))
        self.assertEqual(sim.ajouterIncendie(Position(3, 3), 5).nom, "f3")

    def test_supprimer_un_robot(self):
        sim = simulateur_plat(self)
        sim.positionnerBase(Position(0, 0))
        r = sim.ajouterRobot(profil())
        sim.supprimerRobot(r)
        self.assertEqual(len(sim.robots), 0)


class TestCycleDeVie(unittest.TestCase):
    def test_lancer_exige_un_scenario_complet(self):
        sim = simulateur_plat(self)
        with self.assertRaises(ErreurEtat) as ctx:
            sim.lancer()
        message = str(ctx.exception)
        for manque in ("la base", "robot", "incendie"):
            self.assertIn(manque, message)
        self.assertIs(sim.etat, EtatSimulation.CONFIGURATION)

    def test_transitions_normales(self):
        sim = scenario_simple(self)
        sim.lancer()
        self.assertIs(sim.etat, EtatSimulation.EN_COURS)
        self.assertTrue(sim.horloge.active)
        sim.mettreEnPause()
        self.assertIs(sim.etat, EtatSimulation.EN_PAUSE)
        self.assertFalse(sim.horloge.active)
        sim.reprendre()
        self.assertIs(sim.etat, EtatSimulation.EN_COURS)
        sim.arreter()
        self.assertIs(sim.etat, EtatSimulation.TERMINEE)
        self.assertEqual(sim.raisonFin, FIN_ARRET_UTILISATEUR)
        sim.reinitialiser()
        self.assertIs(sim.etat, EtatSimulation.CONFIGURATION)

    def test_transitions_interdites(self):
        sim = scenario_simple(self)
        for operation in (sim.mettreEnPause, sim.reprendre, sim.arreter):
            with self.assertRaises(ErreurEtat, msg=operation.__name__):
                operation()
        sim.lancer()
        for operation in (sim.lancer, sim.reprendre,
                          lambda: sim.positionnerBase(Position(1, 1)),
                          lambda: sim.ajouterIncendie(Position(3, 3), 5),
                          lambda: sim.chargerCarte("x.png")):
            with self.assertRaises(ErreurEtat):
                operation()

    def test_la_pause_fige_les_ticks(self):
        sim = scenario_simple(self)
        sim.lancer()
        sim.horloge.avancer(3)
        sim.mettreEnPause()
        position = sim.robots[0].position
        sim.onTick()                                          # même un tick forcé est ignoré
        self.assertEqual(sim.numeroTick, 3)
        self.assertEqual(sim.robots[0].position, position)

    def test_fin_quand_tous_les_feux_sont_eteints(self):
        sim = scenario_simple(self)
        espion = Espion()
        sim.abonner(espion)
        sim.lancer()
        derouler(sim)
        self.assertIs(sim.etat, EtatSimulation.TERMINEE)
        self.assertEqual(sim.raisonFin, FIN_TOUS_FEUX_ETEINTS)
        self.assertTrue(sim.estTerminee())
        self.assertEqual(espion.fins, 1)
        self.assertGreater(espion.actualisations, 3)
        self.assertFalse(sim.horloge.active)

    def test_tick_max(self):
        sim = scenario_simple(self, tickMax=2)
        sim.lancer()
        derouler(sim)
        self.assertEqual(sim.numeroTick, 2)
        self.assertEqual(sim.raisonFin, FIN_TICK_MAX)

    def test_bilan(self):
        sim = scenario_simple(self)
        sim.lancer()
        derouler(sim)
        bilan = sim.bilan()
        self.assertEqual(bilan["incendiesEteints"], 1)
        self.assertAlmostEqual(bilan["robots"][0]["eauVersee"], 20.0)
        self.assertEqual(bilan["robots"][0]["missions"], 1)

    def test_reinitialisation_restaure_le_scenario_initial(self):
        sim = scenario_simple(self)
        sim.lancer()
        derouler(sim)
        sim.reinitialiser()
        r = sim.robots[0]
        self.assertEqual(sim.numeroTick, 0)
        self.assertEqual(r.position, Position(0, 2))
        self.assertIs(r.etat, EtatRobot.AU_REPOS)
        self.assertAlmostEqual(r.niveauEau, 50)
        self.assertAlmostEqual(sim.incendies[0].intensite, 20)
        self.assertEqual(r.eauVersee, 0)

    def test_reinitialisation_donne_une_simulation_identique(self):
        sim = scenario_simple(self)
        sim.lancer()
        derouler(sim)
        premier = sim.bilan()
        sim.reinitialiser()
        sim.lancer()
        derouler(sim)
        self.assertEqual(sim.bilan(), premier)

    def test_reinitialiser_pendant_la_simulation(self):
        sim = scenario_simple(self)
        sim.lancer()
        sim.horloge.avancer(2)
        sim.reinitialiser()
        self.assertIs(sim.etat, EtatSimulation.CONFIGURATION)
        self.assertFalse(sim.horloge.active)

    def test_reinitialiser_en_configuration_ne_fait_rien(self):
        sim = scenario_simple(self)
        sim.reinitialiser()
        self.assertIs(sim.etat, EtatSimulation.CONFIGURATION)

    def test_acceleration(self):
        sim = scenario_simple(self)
        sim.accelerer(4)
        self.assertAlmostEqual(sim.horloge.frequence, FREQUENCE_BASE * 4)
        sim.lancer()
        self.assertAlmostEqual(sim.horloge.frequence, FREQUENCE_BASE * 4)
        sim.accelerer(1)
        self.assertAlmostEqual(sim.horloge.frequence, FREQUENCE_BASE)
        with self.assertRaises(ValueError):
            sim.accelerer(0)

    def test_observateur_defaillant_n_arrete_pas_la_simulation(self):
        class Casse(ObservateurSimulation):
            def actualiser(self):
                raise RuntimeError("boum")

            def afficherFin(self):
                raise RuntimeError("boum")

        sim = scenario_simple(self)
        sim.abonner(Casse())
        with self.assertLogs("firestroumpf.simulation", level="ERROR"):
            sim.lancer()
            derouler(sim)
        self.assertIs(sim.etat, EtatSimulation.TERMINEE)

    def test_feu_inaccessible_reste_actif(self):
        d = dossier_temporaire(self)
        f = os.path.join(d, "mur.pgm")
        ecrire_pgm([[0, 0, 255, 0, 0]] * 3, f)
        sim = Simulateur(horloge=HorlogeManuelle(), tickMax=30)
        sim.chargerCarte(f)
        sim.positionnerBase(Position(0, 1))
        sim.ajouterRobot(profil())
        sim.ajouterIncendie(Position(4, 1), 10)
        sim.lancer()
        derouler(sim)
        self.assertEqual(sim.raisonFin, FIN_TICK_MAX)
        self.assertFalse(sim.incendies[0].estEteint())


class TestScenarioDeuxRobotsDeuxFeux(unittest.TestCase):
    """Reproduit le diagramme de séquence détaillé : 2 robots, 2 feux, protocole d'attribution."""

    def test_deroulement(self):
        sim = simulateur_plat(self, 40, 20, tickMax=500)
        sim.positionnerBase(Position(0, 10))
        r1 = sim.ajouterRobot(profil(TypeRobot.CHENILLES, "r1", vitesse=1.0, eau=40, puissance=10))
        r2 = sim.ajouterRobot(profil(TypeRobot.ROUES, "r2", vitesse=2.0, eau=40, puissance=10))
        f1 = sim.ajouterIncendie(Position(30, 5), 60)         # plus gros que 1 réservoir
        f2 = sim.ajouterIncendie(Position(8, 15), 20)
        sim.lancer()
        sim.horloge.avancer()                                 # tick 1 : première attribution
        self.assertEqual({r.mission.incendie for r in (r1, r2)}, {f1, f2})
        self.assertIs(r2.mission.incendie, f2)                # le robot rapide prend le feu le plus proche de lui
        self.assertTrue(all(r.etat is EtatRobot.EN_ROUTE for r in (r1, r2)))
        derouler(sim)
        self.assertIs(sim.etat, EtatSimulation.TERMINEE)
        self.assertTrue(f1.estEteint() and f2.estEteint())
        self.assertGreaterEqual(r1.missionsAcceptees + r2.missionsAcceptees, 3)  # renfort sur f1


class TestHorlogeTempsReel(unittest.TestCase):
    def test_emet_des_ticks_a_la_frequence_demandee(self):
        compteur = []

        class Obs:
            def onTick(self):
                compteur.append(time.monotonic())

        h = Horloge(100.0)
        h.abonner(Obs())
        h.demarrer()
        time.sleep(0.25)
        h.arreter()
        n = len(compteur)
        self.assertTrue(15 <= n <= 30, n)
        time.sleep(0.1)
        self.assertEqual(len(compteur), n)                    # bien arrêtée

    def test_frequence_modifiable_a_chaud(self):
        compteur = []

        class Obs:
            def onTick(self):
                compteur.append(1)

        h = Horloge(20.0)
        h.abonner(Obs())
        h.demarrer()
        time.sleep(0.2)
        lents = len(compteur)
        h.setFrequence(200.0)
        time.sleep(0.2)
        h.arreter()
        self.assertGreater(len(compteur) - lents, 3 * lents)

    def test_frequence_invalide(self):
        with self.assertRaises(ValueError):
            Horloge(0)
        with self.assertRaises(ValueError):
            Horloge(2).setFrequence(-1)

    def test_simulation_complete_en_temps_reel(self):
        sim = Simulateur(horloge=Horloge(400.0), tickMax=2000)
        d = dossier_temporaire(self)
        f = os.path.join(d, "c.pgm")
        ecrire_pgm([[0] * 20] * 5, f)
        sim.chargerCarte(f)
        sim.positionnerBase(Position(0, 2))
        sim.ajouterRobot(profil(vitesse=2.0, eau=50, puissance=10))
        sim.ajouterIncendie(Position(10, 2), 20)
        fin = threading.Event()

        class Obs(ObservateurSimulation):
            def actualiser(self):
                pass

            def afficherFin(self):
                fin.set()

        sim.abonner(Obs())
        sim.lancer()
        self.assertTrue(fin.wait(5.0))
        self.assertIs(sim.etat, EtatSimulation.TERMINEE)
        self.assertEqual(sim.raisonFin, FIN_TOUS_FEUX_ETEINTS)

    def test_horloge_manuelle(self):
        h = HorlogeManuelle()
        n = []
        h.abonner(type("O", (), {"onTick": lambda self: n.append(1)})())
        self.assertEqual(h.avancer(5), 0)                     # inactive : rien
        h.demarrer()
        self.assertEqual(h.avancer(5), 5)
        h.arreter()
        self.assertEqual(len(n), 5)


if __name__ == "__main__":
    unittest.main()
