"""Scénarios : enregistrement et chargement d'une configuration (carte, base, robots, feux).

Fonctionnalité complémentaire au modèle UML : elle évite de replacer à la main
les éléments à chaque lancement et permet d'exécuter des simulations
reproductibles (tests, démonstrations, mode console).
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict

from .carte.position import Position
from .erreurs import ErreurCarte, ErreurFireStroumpf, ErreurScenario
from .robots.profil import ProfilRobot
from .simulation.simulateur import Simulateur

VERSION_FORMAT = 1


def _position(valeur: Any, libelle: str) -> Position:
    try:
        x, y = valeur
        return Position(int(x), int(y))
    except (TypeError, ValueError) as exc:
        raise ErreurScenario(f"{libelle} : position invalide {valeur!r} (attendu [x, y]).") from exc


def charger_scenario(simulateur: Simulateur, fichier: str) -> None:
    """Charge un scénario JSON dans un simulateur à l'état CONFIGURATION.

    Le chemin de la carte est interprété relativement au fichier de scénario.
    """
    try:
        with open(fichier, encoding="utf-8") as f:
            donnees: Dict[str, Any] = json.load(f)
    except FileNotFoundError as exc:
        raise ErreurScenario(f"Scénario introuvable : {fichier}") from exc
    except (OSError, ValueError) as exc:
        raise ErreurScenario(f"Scénario illisible ({os.path.basename(fichier)}) : {exc}") from exc
    if not isinstance(donnees, dict) or "carte" not in donnees:
        raise ErreurScenario("Scénario invalide : le champ « carte » est obligatoire.")

    dossier = os.path.dirname(os.path.abspath(fichier))
    chemin_carte = os.path.normpath(os.path.join(dossier, donnees["carte"]))
    try:
        simulateur.chargerCarte(chemin_carte, inverser=bool(donnees.get("inverser", False)))
        if "base" in donnees:
            simulateur.positionnerBase(_position(donnees["base"], "base"))
        for i, brut in enumerate(donnees.get("robots", []), 1):
            simulateur.ajouterRobot(ProfilRobot.depuisDict(brut))
        for i, brut in enumerate(donnees.get("incendies", []), 1):
            if not isinstance(brut, dict) or "position" not in brut or "intensite" not in brut:
                raise ErreurScenario(f"incendie {i} : champs « position » et « intensite » requis.")
            simulateur.ajouterIncendie(_position(brut["position"], f"incendie {i}"),
                                       float(brut["intensite"]))
    except ErreurCarte:
        raise
    except ErreurFireStroumpf as exc:
        raise ErreurScenario(f"Scénario {os.path.basename(fichier)} : {exc}") from exc


def sauver_scenario(simulateur: Simulateur, fichier: str) -> None:
    """Enregistre la configuration courante (la carte est référencée, pas copiée)."""
    if simulateur.fichierCarte is None:
        raise ErreurScenario("Aucune carte chargée : rien à enregistrer.")
    dossier = os.path.dirname(os.path.abspath(fichier))
    try:
        carte = os.path.relpath(simulateur.fichierCarte, dossier)
    except ValueError:                      # autre lecteur sous Windows
        carte = os.path.abspath(simulateur.fichierCarte)
    donnees: Dict[str, Any] = {
        "version": VERSION_FORMAT,
        "carte": carte.replace(os.sep, "/"),
        "inverser": simulateur.inverser,
        "base": list(simulateur.base.position) if simulateur.base else None,
        "robots": [r.profil.versDict() for r in simulateur.robots],
        "incendies": [{"position": list(f.position), "intensite": f.intensiteInitiale}
                      for f in simulateur.incendies],
    }
    if donnees["base"] is None:
        del donnees["base"]
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=2)
        f.write("\n")
