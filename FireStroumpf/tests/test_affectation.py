import logging
import unittest

from firestroumpf.affectation import Manager, Offre, StrategiePlusProche
from firestroumpf.carte import Position
from firestroumpf.chemin import Chemin
from firestroumpf.robots import EtatRobot, TypeRobot
from tests.outils import profil, simulateur_plat


def offre(robot, feu, d):
    return Offre(robot, feu, Chemin([Position(0, 0), Position(1, 0)], [d]))


class TestStrategiePlusProche(unittest.TestCase):
    def setUp(self):
        self.sim = simulateur_plat(self, 30, 10)
        self.sim.positionnerBase(Position(0, 0))
        self.r1 = self.sim.ajouterRobot(profil(nom="r1"))
        self.r2 = self.sim.ajouterRobot(profil(nom="r2"))
        self.f1 = self.sim.ajouterIncendie(Position(20, 5), 50)
        self.f2 = self.sim.ajouterIncendie(Position(10, 8), 50)
        self.feux = [self.f1, self.f2]

    def test_chaque_feu_prend_son_plus_proche(self):
        # valeurs du diagramme de séquence : f1 (12, 7), f2 (5, 9)
        offres = [offre(self.r1, self.f1, 12), offre(self.r2, self.f1, 7),
                  offre(self.r1, self.f2, 5), offre(self.r2, self.f2, 9)]
        retenues = StrategiePlusProche().affecter(self.feux, offres)
        self.assertEqual([(o.robot.nom, o.incendie.nom) for o in retenues],
                         [("r2", "f1"), ("r1", "f2")])

    def test_un_robot_proche_de_deux_feux_n_en_prend_qu_un(self):
        offres = [offre(self.r1, self.f1, 2), offre(self.r1, self.f2, 3),
                  offre(self.r2, self.f1, 10), offre(self.r2, self.f2, 20)]
        retenues = StrategiePlusProche().affecter(self.feux, offres)
        self.assertEqual(len(retenues), 2)
        self.assertEqual(len({id(o.robot) for o in retenues}), 2)
        self.assertEqual({(o.robot.nom, o.incendie.nom) for o in retenues},
                         {("r1", "f1"), ("r2", "f2")})

    def test_un_seul_robot_libre(self):
        retenues = StrategiePlusProche().affecter(self.feux, [offre(self.r1, self.f1, 4),
                                                              offre(self.r1, self.f2, 3)])
        self.assertEqual([(o.robot.nom, o.incendie.nom) for o in retenues], [("r1", "f2")])

    def test_plusieurs_robots_sur_le_meme_feu(self):
        offres = [offre(self.r1, self.f1, 4), offre(self.r2, self.f1, 5)]
        self.assertEqual(len(StrategiePlusProche().affecter(self.feux, offres)), 1)
        self.assertEqual(len(StrategiePlusProche(robotsParIncendie=2).affecter(self.feux, offres)), 2)

    def test_aucune_offre(self):
        self.assertEqual(StrategiePlusProche().affecter(self.feux, []), [])

    def test_egalite_arbitraire_mais_reproductible(self):
        offres = [offre(self.r1, self.f1, 5), offre(self.r2, self.f1, 5)]
        choix = {StrategiePlusProche(graine=g).affecter(self.feux, offres)[0].robot.nom
                 for g in range(30)}
        self.assertEqual(choix, {"r1", "r2"})                  # les deux peuvent être choisis...
        a = StrategiePlusProche(graine=7).affecter(self.feux, offres)[0].robot.nom
        b = StrategiePlusProche(graine=7).affecter(self.feux, offres)[0].robot.nom
        self.assertEqual(a, b)                                 # ...mais une graine donne toujours le même

    def test_parametre_invalide(self):
        with self.assertRaises(ValueError):
            StrategiePlusProche(robotsParIncendie=0)


class TestManager(unittest.TestCase):
    def setUp(self):
        self.sim = simulateur_plat(self, 30, 10)
        self.sim.positionnerBase(Position(0, 0))
        self.r1 = self.sim.ajouterRobot(profil(nom="r1", eau=100, puissance=10))
        self.r2 = self.sim.ajouterRobot(profil(nom="r2", eau=100, puissance=10))
        self.f1 = self.sim.ajouterIncendie(Position(20, 0), 50)
        self.manager = self.sim.manager

    def test_protocole_proposition_offre_acceptation(self):
        retenues = self.manager.affecterIncendies()
        self.assertEqual(len(retenues), 1)                    # un seul feu : un robot par tour
        self.assertIs(retenues[0].incendie, self.f1)
        occupes = [r for r in (self.r1, self.r2) if r.etat is EtatRobot.EN_ROUTE]
        self.assertEqual(len(occupes), 1)

    def test_les_robots_occupes_refusent(self):
        self.manager.affecterIncendies()
        offres = self.manager.collecterOffres()
        self.assertEqual(len(offres), 1)                      # le robot en route a refusé

    def test_feu_couvert_n_attire_pas_de_renfort(self):
        # r1 transporte 100 L pour un feu de 50 : inutile d'envoyer r2
        self.manager.affecterIncendies()
        self.assertEqual(self.manager.affecterIncendies(), [])
        self.assertEqual(sum(r.etat is EtatRobot.EN_ROUTE for r in (self.r1, self.r2)), 1)

    def test_renfort_quand_l_eau_ne_suffit_pas(self):
        gros = self.sim.ajouterIncendie(Position(25, 5), 150)
        self.manager.affecterIncendies()                      # f1 et gros : un robot chacun
        self.assertEqual(sum(r.etat is EtatRobot.EN_ROUTE for r in (self.r1, self.r2)), 2)

    def test_pas_d_offre_pour_un_feu_inaccessible(self):
        sim = simulateur_plat(self, 10, 5)
        sim.positionnerBase(Position(0, 0))
        sim.ajouterRobot(profil())
        # mur complet entre la base et le feu
        from firestroumpf.carte import Carte
        niveaux = [[0] * 10 for _ in range(5)]
        for y in range(5):
            niveaux[y][5] = 255
        sim._carte = Carte(niveaux)
        sim.robots[0].rattacher(sim.base, sim.carte, sim.algorithme)
        sim.ajouterIncendie(Position(8, 2), 10)
        self.assertEqual(sim.manager.affecterIncendies(), [])
        self.assertIs(sim.robots[0].etat, EtatRobot.AU_REPOS)

    def test_trace_du_protocole(self):
        messages = []

        class Collecteur(logging.Handler):
            def emit(self, record):
                messages.append(record.getMessage())

        logger = logging.getLogger("firestroumpf.protocole")
        h = Collecteur()
        ancien = logger.level
        logger.addHandler(h)
        logger.setLevel(logging.INFO)
        self.addCleanup(lambda: (logger.removeHandler(h), logger.setLevel(ancien)))
        self.manager.affecterIncendies()
        self.assertEqual(messages[0], "manager -> r1 : recevoirProposition(f1)")
        self.assertTrue(messages[1].startswith("r1 -> manager : offre(d="))
        self.assertEqual(messages[2], "manager -> r2 : recevoirProposition(f1)")
        self.assertTrue(messages[3].startswith("r2 -> manager : offre(d="))
        self.assertTrue(messages[4].startswith("manager -> r") and "accepterMission(f1)" in messages[4])

    def test_changer_de_strategie(self):
        s = StrategiePlusProche(robotsParIncendie=2)
        self.manager.setStrategie(s)
        self.assertIs(self.manager.strategie, s)


if __name__ == "__main__":
    unittest.main()
