import os
import unittest
from unittest import mock

from firestroumpf.carte import (Base, Carte, Case, Incendie, LecteurCarte, Position,
                                DIFFICULTE_MAX)
from firestroumpf.erreurs import ErreurCarte, ErreurPlacement
from tests.outils import PILLOW, RACINE, dossier_temporaire, ecrire_pgm, sans_pillow


class TestPosition(unittest.TestCase):
    def test_egalite_et_hachage(self):
        self.assertEqual(Position(1, 2), Position(1, 2))
        self.assertEqual(len({Position(1, 2), Position(1, 2), Position(2, 1)}), 2)

    def test_distances(self):
        self.assertAlmostEqual(Position(0, 0).distanceOctile(Position(3, 0)), 3.0)
        self.assertAlmostEqual(Position(0, 0).distanceOctile(Position(2, 2)), 2 * 2 ** 0.5)
        self.assertEqual(Position(0, 0).distanceChebyshev(Position(3, -5)), 5)

    def test_depaquetage(self):
        x, y = Position(4, 7)
        self.assertEqual((x, y), (4, 7))


class TestCase(unittest.TestCase):
    def test_franchissable_sauf_255(self):
        self.assertTrue(Case(Position(0, 0), 0).estFranchissable())
        self.assertTrue(Case(Position(0, 0), 254).estFranchissable())
        self.assertFalse(Case(Position(0, 0), DIFFICULTE_MAX).estFranchissable())

    def test_difficulte_normalisee(self):
        self.assertAlmostEqual(Case(Position(0, 0), 0).difficulteNormalisee, 0.0)
        self.assertAlmostEqual(Case(Position(0, 0), 255).difficulteNormalisee, 1.0)


class TestCarte(unittest.TestCase):
    def test_dimensions(self):
        c = Carte([[0, 0, 0], [0, 0, 0]])
        self.assertEqual((c.largeur, c.hauteur), (3, 2))

    def test_refuse_cartes_invalides(self):
        for mauvais in ([], [[]], [[0, 0], [0]], [[0, 256]], [[-1, 0]]):
            with self.assertRaises(ErreurCarte, msg=str(mauvais)):
                Carte(mauvais)

    def test_getCase_et_hors_carte(self):
        c = Carte([[0, 9], [0, 0]])
        self.assertEqual(c.getCase(Position(1, 0)).difficulte, 9)
        self.assertIs(c.getCase(Position(1, 0)), c.getCase(Position(1, 0)))  # cache
        with self.assertRaises(ErreurPlacement):
            c.getCase(Position(2, 0))

    def test_voisins_centre_et_coin(self):
        c = Carte([[0] * 3 for _ in range(3)])
        self.assertEqual(len(c.voisins(Position(1, 1))), 8)
        self.assertEqual(len(c.voisins(Position(0, 0))), 3)

    def test_voisins_excluent_obstacles(self):
        c = Carte([[0, 255, 0], [0, 0, 0], [0, 0, 0]])
        positions = {v.position for v in c.voisins(Position(1, 1))}
        self.assertNotIn(Position(1, 0), positions)

    def test_pas_de_diagonale_qui_coupe_un_coin(self):
        c = Carte([[0, 255], [0, 0]])
        # depuis (0,1) la diagonale vers (1,0) passerait entre (0,0) libre et (1,1) libre
        self.assertIn(Position(1, 0), {v.position for v in Carte([[0, 0], [0, 0]]).voisins(Position(0, 1))})
        c = Carte([[0, 0], [255, 0]])
        # (0,1) est un obstacle : on ne peut pas aller de (0,0) à (1,1) en diagonale
        self.assertNotIn(Position(1, 1), {v.position for v in c.voisins(Position(0, 0))})

    def test_estAdjacente(self):
        c = Carte([[0] * 4 for _ in range(4)])
        self.assertTrue(c.estAdjacente(Position(1, 1), Position(2, 2)))
        self.assertTrue(c.estAdjacente(Position(1, 1), Position(1, 2)))
        self.assertFalse(c.estAdjacente(Position(1, 1), Position(1, 1)))
        self.assertFalse(c.estAdjacente(Position(0, 0), Position(2, 0)))


class TestBaseEtIncendie(unittest.TestCase):
    def test_incendie_recoit_de_l_eau(self):
        f = Incendie(Position(1, 1), 30, numero=1)
        f.recevoirEau(10)
        self.assertAlmostEqual(f.intensite, 20)
        self.assertFalse(f.estEteint())
        f.recevoirEau(500)
        self.assertEqual(f.intensite, 0)
        self.assertTrue(f.estEteint())

    def test_incendie_reinitialise(self):
        f = Incendie(Position(1, 1), 30)
        f.recevoirEau(30)
        f.reinitialiser()
        self.assertAlmostEqual(f.intensite, 30)

    def test_incendie_intensite_invalide(self):
        with self.assertRaises(ErreurPlacement):
            Incendie(Position(0, 0), 0)
        with self.assertRaises(ValueError):
            Incendie(Position(0, 0), 5).recevoirEau(-1)


class TestLecteurCarte(unittest.TestCase):
    def setUp(self):
        self.dossier = dossier_temporaire(self)

    def test_lit_un_pgm(self):
        f = os.path.join(self.dossier, "c.pgm")
        ecrire_pgm([[0, 10, 255], [3, 4, 5]], f)
        c = LecteurCarte().lire(f)
        self.assertEqual((c.largeur, c.hauteur), (3, 2))
        self.assertEqual(c.getCase(Position(1, 0)).difficulte, 10)
        self.assertFalse(c.getCase(Position(2, 0)).estFranchissable())

    def test_inversion_des_niveaux(self):
        f = os.path.join(self.dossier, "c.pgm")
        ecrire_pgm([[0, 255]], f)
        c = LecteurCarte().lire(f, inverser=True)
        self.assertEqual(c.getCase(Position(0, 0)).difficulte, 255)
        self.assertEqual(c.getCase(Position(1, 0)).difficulte, 0)

    def test_fichier_introuvable(self):
        with self.assertRaises(ErreurCarte):
            LecteurCarte().lire(os.path.join(self.dossier, "absent.png"))

    def test_fichier_illisible(self):
        f = os.path.join(self.dossier, "faux.png")
        with open(f, "wb") as fh:
            fh.write(b"ceci n'est pas une image")
        with self.assertRaisesRegex(ErreurCarte, "illisible|non supporté"):
            LecteurCarte().lire(f)

    def test_reduction_des_grandes_images(self):
        f = os.path.join(self.dossier, "grande.pgm")
        ecrire_pgm([[100] * 400 for _ in range(200)], f)
        c = LecteurCarte().lire(f, tailleMax=100)
        self.assertEqual((c.largeur, c.hauteur), (100, 50))
        c = LecteurCarte().lire(f, tailleMax=150)                # facteur 3 : 134 x 67
        self.assertEqual((c.largeur, c.hauteur), (134, 67))
        self.assertLessEqual(max(c.largeur, c.hauteur), 150)
        self.assertEqual(c.getCase(Position(10, 10)).difficulte, 100)

    def test_un_mur_fin_survit_a_la_reduction(self):
        """Un obstacle de 1 pixel ne doit jamais disparaître (sinon les robots le traverseraient)."""
        for epaisseur_x in (50, 51, 52, 53, 199, 200):
            with self.subTest(x=epaisseur_x):
                f = os.path.join(self.dossier, f"mur{epaisseur_x}.pgm")
                ecrire_pgm([[255 if x == epaisseur_x else 0 for x in range(400)] for _ in range(200)], f)
                c = LecteurCarte().lire(f, tailleMax=100)
                for y in range(c.hauteur):                       # le mur est continu de haut en bas
                    self.assertTrue(any(not c.getCase(Position(x, y)).estFranchissable()
                                        for x in range(c.largeur)), f"ligne {y}")
                self.assertTrue(all(c.getCase(Position(x, 3)).difficulte <= 254
                                    or not c.getCase(Position(x, 3)).estFranchissable()
                                    for x in range(c.largeur)))

    def test_aucun_obstacle_isole_ne_disparait(self):
        """Propriété : quel que soit l'emplacement d'un pixel obstacle, la carte réduite en garde un."""
        import random
        rng = random.Random(5)
        for essai in range(60):
            largeur, hauteur = rng.randint(120, 400), rng.randint(120, 400)
            ox, oy = rng.randrange(largeur), rng.randrange(hauteur)
            niveaux = [[0] * largeur for _ in range(hauteur)]
            niveaux[oy][ox] = 255
            f = os.path.join(self.dossier, "iso.pgm")
            ecrire_pgm(niveaux, f)
            for pillow in (True, False):
                with self.subTest(essai=essai, pillow=pillow):
                    if pillow:
                        c = LecteurCarte().lire(f, tailleMax=50)
                    else:
                        with mock.patch.dict("sys.modules", {"PIL": None}):
                            c = LecteurCarte().lire(f, tailleMax=50)
                    obstacles = [(x, y) for y in range(c.hauteur) for x in range(c.largeur)
                                 if not c.getCase(Position(x, y)).estFranchissable()]
                    self.assertEqual(len(obstacles), 1)

    def test_pas_de_faux_obstacle_a_la_reduction(self):
        f = os.path.join(self.dossier, "dense.pgm")
        ecrire_pgm([[254] * 300 for _ in range(300)], f)         # très difficile mais franchissable
        c = LecteurCarte().lire(f, tailleMax=50)
        self.assertTrue(all(c.getCase(Position(x, y)).estFranchissable()
                            for x in range(c.largeur) for y in range(c.hauteur)))

    @sans_pillow
    def test_reduction_identique_avec_et_sans_pillow(self):
        f = os.path.join(self.dossier, "mix.pgm")
        import random
        rng = random.Random(3)
        ecrire_pgm([[255 if rng.random() < 0.01 else rng.randint(0, 200) for _ in range(333)]
                    for _ in range(217)], f)
        avec = LecteurCarte().lire(f, tailleMax=60)
        with mock.patch.dict("sys.modules", {"PIL": None}):
            sans = LecteurCarte().lire(f, tailleMax=60)
        self.assertEqual((avec.largeur, avec.hauteur), (sans.largeur, sans.hauteur))
        for y in range(avec.hauteur):
            for x in range(avec.largeur):
                a, b = avec.getCase(Position(x, y)), sans.getCase(Position(x, y))
                self.assertEqual(a.estFranchissable(), b.estFranchissable())
                self.assertLessEqual(abs(a.difficulte - b.difficulte), 1)    # arrondi de la moyenne

    @sans_pillow
    def test_lit_les_cartes_png_du_depot(self):
        for nom, taille in (("plaine", (80, 60)), ("foret", (100, 80)), ("montagne", (120, 90))):
            c = LecteurCarte().lire(os.path.join(RACINE, "data", "cartes", nom + ".png"))
            self.assertEqual((c.largeur, c.hauteur), taille)

    def test_repli_sans_pillow(self):
        f = os.path.join(self.dossier, "c.pgm")
        ecrire_pgm([[1, 2], [3, 4]], f)
        with mock.patch.dict("sys.modules", {"PIL": None}):
            c = LecteurCarte().lire(f)
        self.assertEqual(c.getCase(Position(1, 1)).difficulte, 4)

    def test_pgm_ascii(self):
        f = os.path.join(self.dossier, "a.pgm")
        with open(f, "w") as fh:
            fh.write("P2\n# commentaire\n2 2\n255\n0 7\n9 255\n")
        with mock.patch.dict("sys.modules", {"PIL": None}):
            c = LecteurCarte().lire(f)
        self.assertEqual(c.getCase(Position(0, 1)).difficulte, 9)


if __name__ == "__main__":
    unittest.main()
