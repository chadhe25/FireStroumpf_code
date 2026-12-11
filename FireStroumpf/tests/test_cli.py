import contextlib
import io
import os
import unittest

from firestroumpf.cli import construire_parseur, main
from tests.outils import sans_pillow, SCENARIOS


def executer(*argv):
    sortie, erreur = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreur):
        try:
            code = main(list(argv))
        except SystemExit as exc:
            code = exc.code
    return code, sortie.getvalue(), erreur.getvalue()


@sans_pillow
class TestConsole(unittest.TestCase):
    def test_execution_nominale(self):
        code, sortie, _ = executer("--console", os.path.join(SCENARIOS, "demo_2robots_2feux.json"))
        self.assertEqual(code, 0)
        self.assertIn("Simulation terminée", sortie)
        self.assertIn("Incendies éteints : 2/2", sortie)

    def test_mode_silencieux_et_dijkstra(self):
        code, sortie, _ = executer("--console", os.path.join(SCENARIOS, "demo_2robots_2feux.json"),
                                   "--silencieux", "--algo", "dijkstra")
        self.assertEqual(code, 0)
        self.assertNotIn("[tick", sortie)
        self.assertIn("algorithme Dijkstra", sortie)

    def test_trace_du_protocole(self):
        code, sortie, _ = executer("--console", os.path.join(SCENARIOS, "demo_2robots_2feux.json"),
                                   "--trace-protocole", "--silencieux")
        self.assertEqual(code, 0)
        self.assertIn("manager -> r1 : recevoirProposition(f1)", sortie)
        self.assertIn("r2 -> manager : offre(d=", sortie)
        self.assertIn("accepterMission(", sortie)

    def test_arret_de_securite_code_de_sortie_1(self):
        code, sortie, _ = executer("--console", os.path.join(SCENARIOS, "foret_equipe.json"),
                                   "--max-ticks", "5", "--silencieux")
        self.assertEqual(code, 1)
        self.assertIn("nombre maximal de ticks", sortie)

    def test_scenario_introuvable(self):
        code, _, erreur = executer("--console", "absent.json")
        self.assertEqual(code, 2)
        self.assertIn("Erreur", erreur)

    def test_options(self):
        p = construire_parseur()
        a = p.parse_args([])
        self.assertIsNone(a.console)
        self.assertEqual(a.algo, "astar")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            p.parse_args(["--algo", "inconnu"])
        code, sortie, _ = executer("--version")
        self.assertIn("FireStroumpf", sortie)


if __name__ == "__main__":
    unittest.main()
