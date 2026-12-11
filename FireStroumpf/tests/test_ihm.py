"""Tests de l'interface Tkinter (ignorés s'il n'y a pas de tkinter ou pas d'écran)."""
import os
import time
import unittest

from tests.outils import PILLOW, RACINE, SCENARIOS, dossier_temporaire

try:
    import tkinter as tk
    from firestroumpf.ihm.dialogue_robot import DialogueRobot
    from firestroumpf.ihm.fenetre_principale import (FenetrePrincipale, MODE_AUCUN, MODE_BASE,
                                                      MODE_INCENDIE)
    from firestroumpf.ihm.vue_carte import couleur_terrain
    _probe = tk.Tk()
    _probe.destroy()
    TK_OK = PILLOW
except Exception:          # pas de tkinter, ou pas d'affichage disponible
    TK_OK = False

from firestroumpf.carte import Position
from firestroumpf.robots import ProfilRobot, TypeRobot
from firestroumpf.simulation import EtatSimulation

PLAINE = os.path.join(RACINE, "data", "cartes", "plaine.png")


@unittest.skipUnless(TK_OK, "tkinter ou affichage indisponible")
class TestFenetre(unittest.TestCase):
    def setUp(self):
        self.messages = []
        test = self

        class Fenetre(FenetrePrincipale):
            def afficherErreur(self, message):
                test.messages.append(("erreur", message))

            def afficherInfo(self, titre, message):
                test.messages.append(("info", message))

        self.f = Fenetre()
        self.addCleanup(lambda: self.f.winfo_exists() and self.f.quitter())
        self.f.update()

    def clic(self, p, bouton=1):
        t = self.f.vue.tailleCase
        self.f.vue.event_generate(f"<Button-{bouton}>", x=int((p.x + 0.5) * t), y=int((p.y + 0.5) * t))
        self.f.update()

    def attendre(self, condition, delai=20.0):
        fin = time.monotonic() + delai
        while not condition() and time.monotonic() < fin:
            self.f.update()
            time.sleep(0.005)
        return condition()

    # ------------------------------------------------------------------
    def test_etat_initial(self):
        self.assertIn("Configuration", self.f._statut.get())
        self.assertTrue(self.f.b_pause.instate(["disabled"]))
        self.assertTrue(self.f.b_arreter.instate(["disabled"]))
        self.assertTrue(self.f.b_reinit.instate(["disabled"]))

    def test_lancer_sans_scenario_affiche_une_erreur(self):
        self.f.cliquerLancer()
        self.assertEqual(self.messages[0][0], "erreur")
        self.assertIs(self.f.simulateur.etat, EtatSimulation.CONFIGURATION)

    def test_preparation_a_la_souris(self):
        f, sim = self.f, self.f.simulateur
        f.chargerFichier(PLAINE)
        self.assertIsNotNone(sim.carte)
        f._mode.set(MODE_BASE)
        self.clic(Position(5, 5))
        self.assertEqual(sim.base.position, Position(5, 5))
        f.nouveauRobot(ProfilRobot.parDefaut(TypeRobot.ROUES, "alpha"))
        self.assertEqual([r.nom for r in sim.robots], ["alpha"])
        f._mode.set(MODE_INCENDIE)
        f._intensite.set("42")
        self.clic(Position(30, 40))
        self.assertEqual(len(sim.incendies), 1)
        self.assertAlmostEqual(sim.incendies[0].intensite, 42)
        self.clic(Position(30, 40), bouton=3)                  # clic droit : retire l'incendie
        self.assertEqual(len(sim.incendies), 0)
        self.assertEqual(self.messages, [])

    def test_clics_refuses(self):
        f = self.f
        f.chargerFichier(PLAINE)
        f._mode.set(MODE_BASE)
        self.clic(Position(40, 25))                            # au milieu du lac
        self.assertIsNone(f.simulateur.base)
        self.assertEqual(self.messages[-1][0], "erreur")
        self.assertIn("infranchissable", self.messages[-1][1])
        f._mode.set(MODE_INCENDIE)
        f._intensite.set("beaucoup")
        self.clic(Position(3, 3))
        self.assertIn("nombre", self.messages[-1][1])

    def test_clic_sans_mode_ne_fait_rien(self):
        self.f.chargerFichier(PLAINE)
        self.f._mode.set(MODE_AUCUN)
        self.clic(Position(5, 5))
        self.assertIsNone(self.f.simulateur.base)

    def test_carte_illisible(self):
        faux = os.path.join(dossier_temporaire(self), "faux.png")
        with open(faux, "wb") as fichier:
            fichier.write(b"pas une image")
        self.f.chargerFichier(faux)
        self.assertEqual(self.messages[-1][0], "erreur")
        self.assertIn("illisible", self.messages[-1][1])

    def test_position_cliquee(self):
        self.f.chargerFichier(PLAINE)
        t = self.f.vue.tailleCase

        class Evt:
            x, y = 3 * t + 1, 4 * t + 1

        self.assertEqual(self.f.vue.positionCliquee(Evt), Position(3, 4))
        Evt.x = -5
        self.assertIsNone(self.f.vue.positionCliquee(Evt))

    def test_scenario_complet_pilote_par_l_horloge_tk(self):
        f, sim = self.f, self.f.simulateur
        f.chargerScenario(os.path.join(SCENARIOS, "demo_2robots_2feux.json"))
        self.assertEqual((len(sim.robots), len(sim.incendies)), (2, 2))
        self.assertEqual(len(f.arbre_robots.get_children()), 2)
        f.reglerVitesse(8)
        self.assertEqual(f._vitesse.get(), "x8")
        f.cliquerLancer()
        self.assertTrue(f.b_pause.instate(["!disabled"]))
        self.assertTrue(f.b_lancer.instate(["disabled"]))
        self.assertTrue(self.attendre(lambda: sim.etat is EtatSimulation.TERMINEE))
        self.assertTrue(all(feu.estEteint() for feu in sim.incendies))
        self.assertEqual(self.messages[-1][0], "info")
        self.assertIn("tous les feux sont éteints", self.messages[-1][1])
        self.assertTrue(f.b_reinit.instate(["!disabled"]))
        f.cliquerReinitialiser()
        self.assertIs(sim.etat, EtatSimulation.CONFIGURATION)
        self.assertEqual(sim.numeroTick, 0)

    def test_pause_et_reprise(self):
        f, sim = self.f, self.f.simulateur
        f.chargerScenario(os.path.join(SCENARIOS, "foret_equipe.json"))
        f.reglerVitesse(8)
        f.cliquerLancer()
        self.attendre(lambda: sim.numeroTick >= 3)
        f.cliquerPause()
        self.assertIs(sim.etat, EtatSimulation.EN_PAUSE)
        self.assertEqual(str(f.b_pause.cget("text")), "Reprendre")
        fige = sim.numeroTick
        t0 = time.monotonic()
        while time.monotonic() - t0 < 0.4:
            f.update()
            time.sleep(0.01)
        self.assertEqual(sim.numeroTick, fige)
        f.cliquerPause()
        self.assertIs(sim.etat, EtatSimulation.EN_COURS)
        self.assertTrue(self.attendre(lambda: sim.numeroTick > fige))
        f.cliquerArreter()
        self.assertIs(sim.etat, EtatSimulation.TERMINEE)
        self.assertIn("arrêt demandé", self.messages[-1][1])

    def test_l_edition_est_bloquee_pendant_la_simulation(self):
        f = self.f
        f.chargerScenario(os.path.join(SCENARIOS, "demo_2robots_2feux.json"))
        f.cliquerLancer()
        self.assertTrue(f.b_carte.instate(["disabled"]))
        self.assertTrue(f.b_robot.instate(["disabled"]))
        f._mode.set(MODE_BASE)
        f.cliquerArreter()
        f.cliquerReinitialiser()
        self.assertTrue(f.b_robot.instate(["!disabled"]))

    def test_changement_d_algorithme(self):
        f = self.f
        f._algo.set("Dijkstra")
        f._changer_algorithme()
        self.assertEqual(f.simulateur.algorithme.nom, "Dijkstra")
        self.assertIn("Dijkstra", f._statut.get())

    def test_enregistrer_et_rouvrir_un_scenario(self):
        f = self.f
        f.chargerScenario(os.path.join(SCENARIOS, "foret_equipe.json"))
        sortie = os.path.join(dossier_temporaire(self), "mon_scenario.json")
        f.enregistrerScenario(sortie)
        self.assertTrue(os.path.isfile(sortie))
        f.cliquerLancer()
        f.cliquerArreter()
        f.chargerScenario(sortie)                              # repasse en configuration puis charge
        self.assertIs(f.simulateur.etat, EtatSimulation.CONFIGURATION)
        self.assertEqual(len(f.simulateur.robots), 4)
        self.assertEqual(self.messages[-1][0], "info")         # seul le bilan a été affiché, aucune erreur
        self.assertFalse([m for m in self.messages if m[0] == "erreur"])

    def test_supprimer_robot_et_incendie_depuis_les_listes(self):
        f, sim = self.f, self.f.simulateur
        f.chargerScenario(os.path.join(SCENARIOS, "demo_2robots_2feux.json"))
        f.arbre_robots.selection_set("0")
        f._supprimer_robot()
        self.assertEqual(len(sim.robots), 1)
        f.arbre_feux.selection_set("1")
        f._supprimer_incendie()
        self.assertEqual(len(sim.incendies), 1)

    def test_les_trajets_peuvent_etre_masques(self):
        f = self.f
        f.chargerScenario(os.path.join(SCENARIOS, "demo_2robots_2feux.json"))
        f.cliquerLancer()
        f.simulateur.onTick()
        f.update()
        self.assertTrue(f.vue.find_withtag("trajet"))
        f._trajets.set(False)
        f._basculer_trajets()
        self.assertFalse(f.vue.find_withtag("trajet"))

    def test_survol_affiche_la_difficulte(self):
        f = self.f
        f.chargerFichier(PLAINE)
        f._survoler(Position(40, 25))
        self.assertIn("infranchissable", f._survol.get())
        f._survoler(Position(1, 1))
        self.assertIn("difficulté", f._survol.get())
        f._survoler(None)
        self.assertEqual(f._survol.get(), "")


@unittest.skipUnless(TK_OK, "tkinter ou affichage indisponible")
class TestDialogueRobot(unittest.TestCase):
    def setUp(self):
        self.racine = tk.Tk()
        self.addCleanup(self.racine.destroy)
        self.d = DialogueRobot(self.racine, nomParDefaut="R1")
        self.racine.update()

    def test_valeurs_par_defaut_valides(self):
        self.assertTrue(self.d.valider())
        self.assertEqual(self.d._profil.nom, "R1")

    def test_saisie_valide(self):
        self.d.nom.set("Pompy")
        self.d.type.set("Roues")
        self.d.vitesse.set("2,5")                              # virgule décimale acceptée
        self.d.capacite.set("120")
        self.d.puissance.set("7")
        self.d.icone.set("losange")
        self.assertTrue(self.d.valider())
        p = self.d._profil
        self.assertEqual((p.nom, p.type, p.vitesseMoyenne, p.capaciteEau, p.puissanceExtinction, p.icone),
                         ("Pompy", TypeRobot.ROUES, 2.5, 120.0, 7.0, "losange"))

    def test_refus_des_champs_invalides(self):
        cas = [("nom", ""), ("vitesse", "-1"), ("vitesse", "abc"), ("capacite", "0"),
               ("puissance", "")]
        for champ, valeur in cas:
            with self.subTest(champ=champ, valeur=valeur):
                d = DialogueRobot(self.racine, nomParDefaut="R1")
                getattr(d, champ).set(valeur)
                self.assertFalse(d.valider())
                self.assertTrue(d.erreur.get())
                self.assertIsNone(d._profil)
                d.destroy()

    def test_changer_de_type_propose_les_valeurs_usuelles(self):
        self.d.type.set("Pattes")
        self.d._appliquer_defauts()
        attendu = ProfilRobot.parDefaut(TypeRobot.PATTES)
        self.assertEqual(float(self.d.capacite.get()), attendu.capaciteEau)
        self.assertEqual(self.d.icone.get(), attendu.icone)


@unittest.skipUnless(TK_OK, "tkinter ou affichage indisponible")
class TestPalette(unittest.TestCase):
    def test_palette(self):
        self.assertEqual(couleur_terrain(255), (31, 41, 55))
        facile, dur = couleur_terrain(0), couleur_terrain(254)
        self.assertNotEqual(facile, dur)
        self.assertGreater(sum(facile), sum(dur))             # le terrain difficile est plus sombre


if __name__ == "__main__":
    unittest.main()
