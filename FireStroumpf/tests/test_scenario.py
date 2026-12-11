import json
import os
import unittest

from firestroumpf.carte import Position
from firestroumpf.chemin import AStar, Dijkstra
from firestroumpf.erreurs import ErreurCarte, ErreurScenario
from firestroumpf.scenario import charger_scenario, sauver_scenario
from firestroumpf.simulation import EtatSimulation, HorlogeManuelle, Simulateur
from tests.outils import sans_pillow, SCENARIOS, dossier_temporaire


def simuler(fichier, algorithme=None, maxi=20000):
    sim = Simulateur(horloge=HorlogeManuelle(), algorithme=algorithme, tickMax=maxi)
    charger_scenario(sim, fichier)
    sim.lancer()
    while sim.etat == EtatSimulation.EN_COURS:
        sim.horloge.avancer(100)
    return sim


@sans_pillow
class TestScenariosDuDepot(unittest.TestCase):
    def test_tous_les_scenarios_se_terminent_feux_eteints(self):
        fichiers = sorted(f for f in os.listdir(SCENARIOS) if f.endswith(".json"))
        self.assertGreaterEqual(len(fichiers), 3)
        for nom in fichiers:
            with self.subTest(scenario=nom):
                sim = simuler(os.path.join(SCENARIOS, nom))
                self.assertEqual(sim.raisonFin, "tous les feux sont éteints")
                self.assertTrue(all(f.estEteint() for f in sim.incendies))

    def test_astar_et_dijkstra_donnent_la_meme_simulation(self):
        f = os.path.join(SCENARIOS, "foret_equipe.json")
        a = simuler(f, AStar()).bilan()
        d = simuler(f, Dijkstra()).bilan()
        self.assertEqual(a["ticks"], d["ticks"])
        self.assertEqual(a["incendiesEteints"], d["incendiesEteints"])

    def test_determinisme(self):
        f = os.path.join(SCENARIOS, "montagne_secours.json")
        self.assertEqual(simuler(f).bilan(), simuler(f).bilan())


@sans_pillow
class TestFichiersScenario(unittest.TestCase):
    def setUp(self):
        self.d = dossier_temporaire(self)

    def ecrire(self, contenu):
        f = os.path.join(self.d, "s.json")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(contenu if isinstance(contenu, str) else json.dumps(contenu))
        return f

    def test_aller_retour(self):
        sim = Simulateur(horloge=HorlogeManuelle())
        charger_scenario(sim, os.path.join(SCENARIOS, "foret_equipe.json"))
        sortie = os.path.join(self.d, "copie.json")
        sauver_scenario(sim, sortie)
        sim2 = Simulateur(horloge=HorlogeManuelle())
        charger_scenario(sim2, sortie)
        self.assertEqual(sim2.base.position, sim.base.position)
        self.assertEqual([r.profil for r in sim2.robots], [r.profil for r in sim.robots])
        self.assertEqual([(f.position, f.intensite) for f in sim2.incendies],
                         [(f.position, f.intensite) for f in sim.incendies])

    def test_sauver_sans_carte(self):
        with self.assertRaises(ErreurScenario):
            sauver_scenario(Simulateur(horloge=HorlogeManuelle()), os.path.join(self.d, "x.json"))

    def test_fichier_absent_ou_invalide(self):
        sim = Simulateur(horloge=HorlogeManuelle())
        with self.assertRaises(ErreurScenario):
            charger_scenario(sim, os.path.join(self.d, "absent.json"))
        with self.assertRaises(ErreurScenario):
            charger_scenario(sim, self.ecrire("{ pas du json"))
        with self.assertRaises(ErreurScenario):
            charger_scenario(sim, self.ecrire({"robots": []}))          # pas de carte

    def test_carte_introuvable(self):
        sim = Simulateur(horloge=HorlogeManuelle())
        with self.assertRaises(ErreurCarte):
            charger_scenario(sim, self.ecrire({"carte": "nulle_part.png"}))

    def test_erreurs_de_contenu_signalees_comme_erreur_de_scenario(self):
        carte = os.path.join(os.path.dirname(SCENARIOS), "cartes", "plaine.png")
        base = {"carte": carte}
        cas = [
            dict(base, base=[999, 999]),                                  # hors carte
            dict(base, base="ici"),                                       # position mal formée
            dict(base, base=[8, 8], robots=[{"nom": "x", "type": "ROUES"}]),   # profil incomplet
            dict(base, base=[8, 8], incendies=[{"position": [3, 3]}]),    # intensité manquante
            dict(base, incendies=[{"position": [3, 3], "intensite": 10}], robots=[{"nom": "r", "type": "ROUES",
                 "vitesseMoyenne": 1, "capaciteEau": 1, "puissanceExtinction": 1}]),   # robot sans base
        ]
        for contenu in cas:
            with self.subTest(contenu=contenu):
                with self.assertRaises(ErreurScenario):
                    charger_scenario(Simulateur(horloge=HorlogeManuelle()), self.ecrire(contenu))


if __name__ == "__main__":
    unittest.main()
