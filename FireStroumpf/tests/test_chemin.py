import random
import unittest

from firestroumpf.carte import Carte, Position
from firestroumpf.chemin import AStar, Chemin, Dijkstra
from firestroumpf.erreurs import ErreurPlacement
from firestroumpf.robots import TypeRobot
from tests.outils import carte_plate, robot_rattache


class TestChemin(unittest.TestCase):
    def test_parcours(self):
        c = Chemin([Position(0, 0), Position(1, 0), Position(2, 0)], [1.0, 2.5])
        self.assertAlmostEqual(c.cout, 3.5)
        self.assertFalse(c.estFini())
        self.assertEqual(c.prochaineCase(), Position(1, 0))
        self.assertAlmostEqual(c.coutProchaineCase(), 1.0)
        self.assertEqual(c.consommer(), Position(1, 0))
        self.assertAlmostEqual(c.coutRestant, 2.5)
        self.assertEqual(c.casesRestantes, [Position(2, 0)])
        c.consommer()
        self.assertTrue(c.estFini())
        self.assertIsNone(c.prochaineCase())
        self.assertIsNone(c.consommer())

    def test_chemin_d_une_case(self):
        c = Chemin([Position(3, 3)])
        self.assertTrue(c.estFini())
        self.assertEqual(c.cout, 0)

    def test_chemin_invalide(self):
        with self.assertRaises(ValueError):
            Chemin([])
        with self.assertRaises(ValueError):
            Chemin([Position(0, 0), Position(1, 0)], [1, 2])


class TestAlgorithmes(unittest.TestCase):
    def setUp(self):
        self.algos = (AStar(), Dijkstra())

    def test_ligne_droite_sur_terrain_plat(self):
        carte = carte_plate(10, 5)
        robot = robot_rattache(carte, vitesse=1.0)
        for a in self.algos:
            chemin = a.plusCourtChemin(carte, Position(0, 0), Position(6, 0), robot)
            self.assertAlmostEqual(chemin.cout, 6.0)
            self.assertEqual(chemin.arrivee, Position(6, 0))

    def test_diagonale_coute_racine_de_2(self):
        carte = carte_plate(10, 10)
        robot = robot_rattache(carte, vitesse=1.0)
        for a in self.algos:
            chemin = a.plusCourtChemin(carte, Position(0, 0), Position(4, 4), robot)
            self.assertAlmostEqual(chemin.cout, 4 * 2 ** 0.5)

    def test_le_cout_depend_de_la_vitesse(self):
        carte = carte_plate(10, 3)
        lent = robot_rattache(carte, vitesse=1.0)
        rapide = robot_rattache(carte, vitesse=2.0)
        a = AStar()
        self.assertAlmostEqual(a.plusCourtChemin(carte, Position(0, 0), Position(5, 0), lent).cout, 5.0)
        self.assertAlmostEqual(a.plusCourtChemin(carte, Position(0, 0), Position(5, 0), rapide).cout, 2.5)

    def test_contournement_d_un_obstacle(self):
        niveaux = [[0] * 7 for _ in range(5)]
        for y in range(4):                       # mur vertical avec ouverture en bas
            niveaux[y][3] = 255
        carte = Carte(niveaux)
        robot = robot_rattache(carte)
        for a in self.algos:
            chemin = a.plusCourtChemin(carte, Position(0, 0), Position(6, 0), robot)
            self.assertIsNotNone(chemin)
            self.assertIn(Position(3, 4), chemin.cases)          # passe par l'ouverture
            self.assertTrue(all(carte.getCase(p).estFranchissable() for p in chemin.cases))

    def test_aucun_chemin(self):
        niveaux = [[0] * 5 for _ in range(5)]
        for i in range(5):
            niveaux[i][2] = 255                                  # mur complet
        carte = Carte(niveaux)
        robot = robot_rattache(carte)
        for a in self.algos:
            self.assertIsNone(a.plusCourtChemin(carte, Position(0, 0), Position(4, 4), robot))

    def test_destination_infranchissable(self):
        carte = Carte([[0, 0, 255]])
        robot = robot_rattache(carte)
        self.assertIsNone(AStar().plusCourtChemin(carte, Position(0, 0), Position(2, 0), robot))

    def test_hors_carte(self):
        carte = carte_plate(4, 4)
        robot = robot_rattache(carte)
        with self.assertRaises(ErreurPlacement):
            AStar().plusCourtChemin(carte, Position(0, 0), Position(9, 9), robot)

    def test_mode_adjacent_s_arrete_avant_le_feu(self):
        carte = carte_plate(10, 3)
        robot = robot_rattache(carte, vitesse=1.0)
        for a in self.algos:
            chemin = a.plusCourtChemin(carte, Position(0, 1), Position(5, 1), robot, adjacent=True)
            self.assertEqual(chemin.arrivee, Position(4, 1))
            self.assertAlmostEqual(chemin.cout, 4.0)

    def test_mode_adjacent_deja_adjacent(self):
        carte = carte_plate(5, 5)
        robot = robot_rattache(carte)
        chemin = AStar().plusCourtChemin(carte, Position(2, 2), Position(3, 3), robot, adjacent=True)
        self.assertTrue(chemin.estFini())
        self.assertEqual(chemin.cout, 0)

    def test_mode_adjacent_feu_sur_un_obstacle(self):
        carte = Carte([[0, 0, 255, 0]])
        robot = robot_rattache(carte)
        chemin = Dijkstra().plusCourtChemin(carte, Position(0, 0), Position(2, 0), robot, adjacent=True)
        self.assertEqual(chemin.arrivee, Position(1, 0))

    def test_les_types_de_robots_choisissent_des_routes_differentes(self):
        # plaine facile en haut (long détour), colline difficile en bas (raccourci)
        niveaux = [[0] * 21 for _ in range(7)]
        for y in range(1, 7):
            for x in range(21):
                niveaux[y][x] = 200
        for y in range(1, 7):
            niveaux[y][0] = 0
            niveaux[y][20] = 0
        carte = Carte(niveaux)
        roues = robot_rattache(carte, type=TypeRobot.ROUES, vitesse=1.0)
        pattes = robot_rattache(carte, type=TypeRobot.PATTES, vitesse=1.0)
        a = AStar()
        c_roues = a.plusCourtChemin(carte, Position(0, 0), Position(20, 6), roues)
        c_pattes = a.plusCourtChemin(carte, Position(0, 0), Position(20, 6), pattes)
        self.assertGreater(c_roues.cout, c_pattes.cout)       # les roues sont pénalisées en terrain difficile

    def test_astar_et_dijkstra_donnent_le_meme_cout_sur_cartes_aleatoires(self):
        rng = random.Random(42)
        for _ in range(40):
            largeur, hauteur = rng.randint(5, 25), rng.randint(5, 25)
            niveaux = [[255 if rng.random() < 0.22 else rng.randint(0, 200)
                        for _ in range(largeur)] for _ in range(hauteur)]
            carte = Carte(niveaux)
            type_robot = rng.choice(list(TypeRobot))
            robot = robot_rattache(carte, type=type_robot, vitesse=rng.choice([0.5, 1.0, 2.0]))
            depart = Position(rng.randrange(largeur), rng.randrange(hauteur))
            but = Position(rng.randrange(largeur), rng.randrange(hauteur))
            adjacent = rng.random() < 0.5
            if not carte.getCase(depart).estFranchissable():
                continue
            a = AStar().plusCourtChemin(carte, depart, but, robot, adjacent=adjacent)
            d = Dijkstra().plusCourtChemin(carte, depart, but, robot, adjacent=adjacent)
            if d is None:
                self.assertIsNone(a)
            else:
                self.assertIsNotNone(a)
                self.assertAlmostEqual(a.cout, d.cout, places=6)

    def test_heuristique_admissible(self):
        a = AStar()
        self.assertAlmostEqual(a.heuristique(Position(0, 0), Position(3, 0), 2.0), 6.0)


if __name__ == "__main__":
    unittest.main()
