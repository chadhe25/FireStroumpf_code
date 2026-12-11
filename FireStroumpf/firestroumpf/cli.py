"""Point d'entrée en ligne de commande : interface graphique ou mode console."""
from __future__ import annotations

import argparse
import logging
import sys
import threading
from typing import List, Optional

from . import __version__
from .chemin import ALGORITHMES
from .erreurs import ErreurFireStroumpf
from .scenario import charger_scenario
from .simulation import (EtatSimulation, Horloge, HorlogeManuelle, ObservateurSimulation,
                         Simulateur)
from .simulation.simulateur import FREQUENCE_BASE


class JournalConsole(ObservateurSimulation):
    """Observateur du mode console : résumé périodique puis bilan final."""

    def __init__(self, simulateur: Simulateur, pas: int, silencieux: bool = False):
        self._sim = simulateur
        self._pas = max(1, pas)
        self._silencieux = silencieux
        self.fini = threading.Event()
        self._dernier = -1

    def actualiser(self) -> None:
        tick = self._sim.numeroTick
        if (self._silencieux or self._sim.etat != EtatSimulation.EN_COURS
                or tick == self._dernier or tick % self._pas):
            return
        self._dernier = tick
        robots = "  ".join(f"{r.nom}:{r.etat.value}({r.position.x},{r.position.y}|"
                           f"{r.niveauEau:.0f}L)" for r in self._sim.robots)
        feux = " ".join(f"{f.nom}={f.intensite:.0f}" for f in self._sim.incendies)
        print(f"[tick {tick:4d}] feux: {feux} | {robots}")

    def afficherFin(self) -> None:
        bilan = self._sim.bilan()
        print()
        print(f"=== Simulation terminée au tick {bilan['ticks']} : {bilan['raison']} ===")
        print(f"Incendies éteints : {bilan['incendiesEteints']}/{bilan['incendies']}")
        for r in bilan["robots"]:
            print(f"  - {r['nom']:<12} {r['type']:<9} missions={r['missions']:<2} "
                  f"eau versée={r['eauVersee']:<7} cases parcourues={r['casesParcourues']}")
        self.fini.set()


class _FiltreTick(logging.Filter):
    """Ajoute le numéro de tick courant aux traces du protocole."""

    def __init__(self, simulateur: Simulateur):
        super().__init__()
        self._sim = simulateur

    def filter(self, record: logging.LogRecord) -> bool:
        record.tick = self._sim.numeroTick
        return True


def construire_parseur() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="firestroumpf",
        description="FireStroumpf - simulateur d'une équipe de robots pompiers.")
    p.add_argument("--version", action="version", version=f"FireStroumpf {__version__}")
    p.add_argument("--scenario", metavar="FICHIER.json",
                   help="scénario à charger dans l'interface graphique")
    p.add_argument("--console", metavar="FICHIER.json",
                   help="exécute le scénario sans interface graphique et affiche le bilan")
    p.add_argument("--algo", choices=sorted(set(ALGORITHMES)), default="astar",
                   help="algorithme de plus court chemin (défaut : astar)")
    p.add_argument("--max-ticks", type=int, default=20000, metavar="N",
                   help="mode console : arrêt de sécurité après N ticks (défaut : 20000)")
    p.add_argument("--pas", type=int, default=10, metavar="N",
                   help="mode console : affiche l'état tous les N ticks (défaut : 10)")
    p.add_argument("--trace-protocole", action="store_true",
                   help="mode console : affiche le dialogue manager <-> robots à chaque tick")
    p.add_argument("--temps-reel", action="store_true",
                   help="mode console : respecte la fréquence de l'horloge au lieu d'aller à pleine vitesse")
    p.add_argument("--frequence", type=float, default=FREQUENCE_BASE, metavar="HZ",
                   help=f"mode console temps réel : ticks par seconde (défaut : {FREQUENCE_BASE:g})")
    p.add_argument("--silencieux", action="store_true",
                   help="mode console : n'affiche que le bilan final")
    return p


def executer_console(args: argparse.Namespace) -> int:
    """Simule un scénario sans interface ; code de sortie 0 si tous les feux sont éteints."""
    horloge = Horloge(args.frequence) if args.temps_reel else HorlogeManuelle(args.frequence)
    simulateur = Simulateur(horloge=horloge, algorithme=ALGORITHMES[args.algo](),
                            tickMax=args.max_ticks)
    journal = JournalConsole(simulateur, args.pas, args.silencieux)
    simulateur.abonner(journal)
    if args.trace_protocole:
        gestionnaire = logging.StreamHandler(sys.stdout)
        gestionnaire.setFormatter(logging.Formatter("      [t={tick:03d}] {message}", style="{"))
        gestionnaire.addFilter(_FiltreTick(simulateur))
        protocole = logging.getLogger("firestroumpf.protocole")
        protocole.addHandler(gestionnaire)
        protocole.setLevel(logging.INFO)
        protocole.propagate = False
    charger_scenario(simulateur, args.console)
    carte = simulateur.carte
    print(f"Scénario {args.console} : carte {carte.largeur}x{carte.hauteur}, "
          f"{len(simulateur.robots)} robot(s), {len(simulateur.incendies)} incendie(s), "
          f"algorithme {simulateur.algorithme.nom}")
    simulateur.lancer()
    if args.temps_reel:
        journal.fini.wait()
    else:
        while simulateur.etat == EtatSimulation.EN_COURS:
            horloge.avancer(50)
    return 0 if simulateur.bilan()["incendiesEteints"] == len(simulateur.incendies) else 1


def lancer_interface(args: argparse.Namespace) -> int:
    try:
        from .ihm.fenetre_principale import FenetrePrincipale
    except ImportError as exc:
        print("Impossible de charger l'interface graphique :", exc, file=sys.stderr)
        print("Installez tkinter (paquet python3-tk sous Linux) ou utilisez --console.",
              file=sys.stderr)
        return 2
    fenetre = FenetrePrincipale(algorithme=ALGORITHMES[args.algo]())
    if args.scenario:
        fenetre.chargerScenario(args.scenario)
    fenetre.mainloop()
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = construire_parseur().parse_args(argv)
    try:
        if args.console:
            return executer_console(args)
        return lancer_interface(args)
    except ErreurFireStroumpf as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
