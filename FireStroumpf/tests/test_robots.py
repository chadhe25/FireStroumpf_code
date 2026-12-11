import unittest

from firestroumpf.carte import Base, Carte, Case, Incendie, Position
from firestroumpf.erreurs import ErreurEtat, ErreurProfil
from firestroumpf.robots import (EtatRobot, FabriqueRobot, Mission, ProfilRobot, RobotChenilles,
                                 RobotPattes, RobotRoues, TypeRobot)
from tests.outils import carte_plate, profil, robot_rattache


class TestProfil(unittest.TestCase):
    def test_profil_valide(self):
        profil().valider()

    def test_champs_invalides(self):
        cas = [dict(nom=""), dict(nom="   "), dict(vitesse=0), dict(vitesse=-1),
               dict(eau=0), dict(puissance=-3), dict(vitesse=float("nan")), dict(vitesse="vite")]
        for kw in cas:
            with self.assertRaises(ErreurProfil, msg=str(kw)):
                profil(**kw).valider()

    def test_type_manquant(self):
        p = profil()
        p.type = None
        with self.assertRaises(ErreurProfil):
            p.valider()

    def test_aller_retour_dict(self):
        p = ProfilRobot.parDefaut(TypeRobot.PATTES, "alpha")
        self.assertEqual(ProfilRobot.depuisDict(p.versDict()), p)

    def test_depuisDict_incomplet(self):
        with self.assertRaises(ErreurProfil):
            ProfilRobot.depuisDict({"nom": "x", "type": "ROUES"})

    def test_type_depuis_texte(self):
        self.assertIs(TypeRobot.depuisTexte("chenilles"), TypeRobot.CHENILLES)
        self.assertIs(TypeRobot.depuisTexte(" Roues "), TypeRobot.ROUES)
        with self.assertRaises(ErreurProfil):
            TypeRobot.depuisTexte("hélicoptère")

    def test_profils_par_defaut_valides_et_differents(self):
        profils = [ProfilRobot.parDefaut(t, "x") for t in TypeRobot]
        for p in profils:
            p.valider()
        self.assertEqual(len({p.capaciteEau for p in profils}), 3)


class TestFabriqueEtTerrain(unittest.TestCase):
    def test_fabrique_instancie_la_bonne_sous_classe(self):
        f = FabriqueRobot()
        self.assertIsInstance(f.creer(profil(TypeRobot.CHENILLES)), RobotChenilles)
        self.assertIsInstance(f.creer(profil(TypeRobot.PATTES)), RobotPattes)
        self.assertIsInstance(f.creer(profil(TypeRobot.ROUES)), RobotRoues)

    def test_fabrique_refuse_un_profil_invalide(self):
        with self.assertRaises(ErreurProfil):
            FabriqueRobot().creer(profil(vitesse=-1))

    def test_cout_croit_avec_la_difficulte(self):
        for t in TypeRobot:
            r = FabriqueRobot().creer(profil(t))
            facile, dur = Case(Position(0, 0), 0), Case(Position(0, 0), 200)
            self.assertLess(r.coutTerrain(facile), r.coutTerrain(dur))

    def test_classement_des_types_selon_le_terrain(self):
        robots = {t: FabriqueRobot().creer(profil(t, vitesse=1.0)) for t in TypeRobot}
        dur = Case(Position(0, 0), 230)
        facile = Case(Position(0, 0), 5)
        # terrain difficile : pattes < chenilles < roues ; terrain facile : tous proches
        self.assertLess(robots[TypeRobot.PATTES].coutTerrain(dur), robots[TypeRobot.CHENILLES].coutTerrain(dur))
        self.assertLess(robots[TypeRobot.CHENILLES].coutTerrain(dur), robots[TypeRobot.ROUES].coutTerrain(dur))
        self.assertAlmostEqual(robots[TypeRobot.ROUES].coutTerrain(facile),
                               robots[TypeRobot.PATTES].coutTerrain(facile), delta=0.15)

    def test_cout_minimal(self):
        r = FabriqueRobot().creer(profil(TypeRobot.ROUES, vitesse=2.0))
        self.assertAlmostEqual(r.coutMinimal(), 0.5)


class TestMachineAEtatsRobot(unittest.TestCase):
    """Chaque test déroule une transition de la machine « MaE Robot »."""

    def setUp(self):
        self.carte = carte_plate(20, 5)
        self.robot = robot_rattache(self.carte, base=Position(0, 2), vitesse=1.0, eau=20, puissance=5)
        self.feu = Incendie(Position(6, 2), 10, numero=1)

    def mission(self):
        chemin = self.robot.calculerChemin(self.feu.position, adjacent=True)
        return Mission(self.feu, chemin, 1)

    def test_etat_initial_au_repos_reservoir_plein_a_la_base(self):
        r = self.robot
        self.assertIs(r.etat, EtatRobot.AU_REPOS)
        self.assertEqual(r.position, Position(0, 2))
        self.assertAlmostEqual(r.niveauEau, 20)
        self.assertTrue(r.estDisponible())

    def test_proposition_donne_une_offre_avec_la_distance(self):
        offre = self.robot.recevoirProposition(self.feu)
        self.assertAlmostEqual(offre.distance, 5.0)       # jusqu'en (5,2)
        self.assertIs(offre.robot, self.robot)

    def test_robot_occupe_refuse(self):
        self.robot.accepterMission(self.mission())
        self.assertIs(self.robot.etat, EtatRobot.EN_ROUTE)
        self.assertFalse(self.robot.estDisponible())
        self.assertIsNone(self.robot.recevoirProposition(self.feu))

    def test_robot_sans_eau_refuse(self):
        self.robot._niveauEau = 0
        self.assertFalse(self.robot.estDisponible())
        self.assertIsNone(self.robot.recevoirProposition(self.feu))

    def test_accepter_une_mission_quand_occupe_est_une_erreur(self):
        self.robot.accepterMission(self.mission())
        with self.assertRaises(ErreurEtat):
            self.robot.accepterMission(self.mission())

    def test_cycle_complet(self):
        r = self.robot
        r.accepterMission(self.mission())
        etats = [r.etat]
        for _ in range(60):
            r.onTick()
            if r.etat != etats[-1]:
                etats.append(r.etat)
            if r.etat is EtatRobot.AU_REPOS:
                break
        self.assertEqual(etats, [EtatRobot.EN_ROUTE, EtatRobot.EN_EXTINCTION,
                                 EtatRobot.EN_RETOUR, EtatRobot.AU_REPOS])
        self.assertTrue(self.feu.estEteint())
        self.assertEqual(r.position, Position(0, 2))
        self.assertAlmostEqual(r.niveauEau, 20)            # réservoir rempli au retour
        self.assertAlmostEqual(r.eauVersee, 10)

    def test_extinction_dure_selon_la_puissance(self):
        feu = Incendie(Position(6, 2), 18, numero=1)         # réservoir 20 L, 5 L par tick
        r = self.robot
        r.accepterMission(Mission(feu, r.calculerChemin(feu.position, adjacent=True)))
        ticks_avec_eau = 0
        for _ in range(100):
            avant = r.eauVersee
            r.onTick()
            ticks_avec_eau += r.eauVersee > avant
            if r.etat is EtatRobot.EN_RETOUR:
                break
        self.assertEqual(ticks_avec_eau, 4)                   # 5 + 5 + 5 + 3
        self.assertTrue(feu.estEteint())
        self.assertAlmostEqual(r.eauVersee, 18)

    def test_reservoir_vide_force_le_retour_et_le_feu_reste(self):
        gros_feu = Incendie(Position(6, 2), 100, numero=2)
        r = self.robot                                       # 20 L, 5 L/tick
        r.accepterMission(Mission(gros_feu, r.calculerChemin(gros_feu.position, adjacent=True)))
        for _ in range(60):
            r.onTick()
            if r.etat is EtatRobot.EN_RETOUR:
                break
        self.assertIs(r.etat, EtatRobot.EN_RETOUR)
        self.assertEqual(r.niveauEau, 0)
        self.assertAlmostEqual(gros_feu.intensite, 80)
        self.assertFalse(r.estDisponible())                  # retourne se remplir avant de repartir

    def test_feu_eteint_par_un_autre_pendant_le_trajet(self):
        r = self.robot
        r.accepterMission(self.mission())
        r.onTick()
        self.feu.recevoirEau(10)                              # un autre robot l'éteint
        r.onTick()
        self.assertIs(r.etat, EtatRobot.EN_RETOUR)
        self.assertIsNone(r.mission)

    def test_nouvelle_mission_pendant_le_retour(self):
        r = self.robot
        r.accepterMission(self.mission())
        for _ in range(60):
            r.onTick()
            if r.etat is EtatRobot.EN_RETOUR:
                break
        r.onTick()
        self.assertIs(r.etat, EtatRobot.EN_RETOUR)
        self.assertGreater(r.niveauEau, 0)
        autre = Incendie(Position(15, 2), 10, numero=2)
        offre = r.recevoirProposition(autre)
        self.assertIsNotNone(offre)                           # un robot en retour reste disponible
        r.accepterMission(Mission(autre, offre.chemin, 99))
        self.assertIs(r.etat, EtatRobot.EN_ROUTE)

    def test_vitesse_deux_cases_par_tick(self):
        rapide = robot_rattache(self.carte, base=Position(0, 2), vitesse=2.0)
        rapide.accepterMission(Mission(self.feu, rapide.calculerChemin(self.feu.position, adjacent=True)))
        rapide.onTick()
        self.assertEqual(rapide.position, Position(2, 2))
        rapide.onTick()
        self.assertEqual(rapide.position, Position(4, 2))

    def test_terrain_difficile_ralentit(self):
        carte = Carte([[0, 0, 0, 0, 0, 0, 0, 0]])
        niveaux = [[0, 200, 200, 0, 0, 0, 0, 0]]
        lent = robot_rattache(Carte(niveaux), base=Position(0, 0), type=TypeRobot.ROUES, vitesse=1.0)
        rapide = robot_rattache(carte, base=Position(0, 0), type=TypeRobot.ROUES, vitesse=1.0)
        cible = Position(4, 0)
        for r in (lent, rapide):
            r._suivre(r.calculerChemin(cible))
        for _ in range(4):
            lent.avancer()
            rapide.avancer()
        self.assertEqual(rapide.position, cible)
        self.assertNotEqual(lent.position, cible)

    def test_robot_deja_adjacent_passe_directement_en_extinction(self):
        feu = Incendie(Position(1, 2), 5, numero=1)
        r = self.robot
        r.accepterMission(Mission(feu, r.calculerChemin(feu.position, adjacent=True)))
        r.onTick()
        self.assertIs(r.etat, EtatRobot.EN_EXTINCTION)

    def test_calculer_chemin_sans_rattachement(self):
        r = FabriqueRobot().creer(profil())
        with self.assertRaises(ErreurEtat):
            r.calculerChemin(Position(1, 1))

    def test_cache_de_chemins_renvoie_des_copies_independantes(self):
        a = self.robot.calculerChemin(Position(8, 2))
        a.consommer()
        b = self.robot.calculerChemin(Position(8, 2))
        self.assertFalse(b.estFini())
        self.assertEqual(b.depart, Position(0, 2))
        self.assertEqual(len(b), len(a))


if __name__ == "__main__":
    unittest.main()
