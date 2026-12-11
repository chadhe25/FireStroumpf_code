"""VueCarte : zone graphique (terrain, base, incendies, robots)."""
from __future__ import annotations

import math
import os
import tkinter as tk
from typing import Callable, Dict, List, Optional, Sequence

from ..carte.base import Base
from ..carte.carte import Carte
from ..carte.incendie import Incendie
from ..carte.position import Position
from ..robots.robot import Robot
from ..robots.types import EtatRobot, TypeRobot

COULEUR_TYPE = {TypeRobot.CHENILLES: "#2563eb", TypeRobot.PATTES: "#16a34a",
                TypeRobot.ROUES: "#9333ea"}
COULEUR_ETAT = {EtatRobot.AU_REPOS: "#ffffff", EtatRobot.EN_ROUTE: "#facc15",
                EtatRobot.EN_EXTINCTION: "#22d3ee", EtatRobot.EN_RETOUR: "#fb923c"}

_FACILE = (222, 240, 198)        # terrain dégagé
_DIFFICILE = (122, 88, 48)       # terrain très difficile
_OBSTACLE = (31, 41, 55)         # infranchissable


def couleur_terrain(niveau: int) -> tuple:
    """Palette de la carte : vert clair (facile) -> brun (difficile) ; ardoise = obstacle."""
    if niveau >= 255:
        return _OBSTACLE
    t = niveau / 254.0
    return tuple(round(a + (b - a) * t) for a, b in zip(_FACILE, _DIFFICILE))


class VueCarte(tk.Canvas):
    """Canevas qui dessine la simulation.

    Le terrain est un bitmap (une image par carte) ; robots, incendies et
    trajets sont des éléments vectoriels redessinés à chaque tick.
    """

    TAILLE_MAX = (860, 540)

    def __init__(self, master, surClic: Optional[Callable[[Position], None]] = None,
                 surClicDroit: Optional[Callable[[Position], None]] = None,
                 surSurvol: Optional[Callable[[Optional[Position]], None]] = None, **kw):
        super().__init__(master, background="#e5e7eb", highlightthickness=0, **kw)
        self._carte: Optional[Carte] = None
        self._tailleCase = 8
        self._image = None
        self._icones: Dict[str, Optional[tk.PhotoImage]] = {}
        self.afficherTrajets = True
        self._surClic, self._surClicDroit, self._surSurvol = surClic, surClicDroit, surSurvol
        self.bind("<Button-1>", lambda e: self._clic(e, self._surClic))
        self.bind("<Button-3>", lambda e: self._clic(e, self._surClicDroit))
        self.bind("<Motion>", lambda e: self._survol(self.positionCliquee(e)))
        self.bind("<Leave>", lambda e: self._survol(None))

    # ------------------------------------------------------------------ géométrie
    @property
    def tailleCase(self) -> int:
        return self._tailleCase

    def positionCliquee(self, evenement) -> Optional[Position]:
        """Case sous le pointeur (coordonnées du canevas défilé), ou ``None`` hors carte."""
        if self._carte is None:
            return None
        x = int(self.canvasx(evenement.x) // self._tailleCase)
        y = int(self.canvasy(evenement.y) // self._tailleCase)
        p = Position(x, y)
        return p if self._carte.contient(p) else None

    def _centre(self, p: Position):
        t = self._tailleCase
        return (p.x + 0.5) * t, (p.y + 0.5) * t

    def _clic(self, evenement, rappel) -> None:
        p = self.positionCliquee(evenement)
        if p is not None and rappel is not None:
            rappel(p)

    def _survol(self, p: Optional[Position]) -> None:
        if self._surSurvol is not None:
            self._surSurvol(p)

    # ------------------------------------------------------------------ dessin
    def dessinerCarte(self, c: Optional[Carte]) -> None:
        """Dessine le terrain (efface tout le reste)."""
        self.delete("all")
        self._carte = c
        self._image = None
        if c is None:
            self.configure(scrollregion=(0, 0, 1, 1))
            return
        t = max(1, min(self.TAILLE_MAX[0] // c.largeur, self.TAILLE_MAX[1] // c.hauteur))
        self._tailleCase = t
        palette = [bytes(couleur_terrain(n)) for n in range(256)]
        pixels = b"".join(palette[n] for n in c.octets())
        entete = f"P6 {c.largeur} {c.hauteur} 255\n".encode()
        image = tk.PhotoImage(data=entete + pixels, format="PPM")
        self._image = image.zoom(t, t) if t > 1 else image
        largeur, hauteur = c.largeur * t, c.hauteur * t
        self.configure(width=min(largeur, self.TAILLE_MAX[0]),
                       height=min(hauteur, self.TAILLE_MAX[1]),
                       scrollregion=(0, 0, largeur, hauteur))
        self.create_image(0, 0, image=self._image, anchor="nw", tags=("carte",))

    def dessinerBase(self, b: Optional[Base]) -> None:
        self.delete("base")
        if b is None or self._carte is None:
            return
        cx, cy = self._centre(b.position)
        r = max(5, self._tailleCase * 0.9)
        self.create_rectangle(cx - r, cy - r, cx + r, cy + r, fill="#0ea5e9", outline="#0c4a6e",
                              width=2, tags=("base",))
        self.create_text(cx, cy, text="B", fill="white", font=("Arial", max(7, int(r)), "bold"),
                         tags=("base",))

    def dessinerIncendies(self, l: Sequence[Incendie]) -> None:
        self.delete("incendie")
        t = self._tailleCase
        for feu in l:
            cx, cy = self._centre(feu.position)
            if feu.estEteint():
                r = max(2, t * 0.35)
                self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#6b7280", outline="",
                                 tags=("incendie",))
                continue
            part = min(1.0, feu.intensite / 150.0)
            r = max(4, t * (0.5 + 1.1 * math.sqrt(part)))
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#f97316", outline="#9a3412",
                             width=2, tags=("incendie",))
            ri = r * 0.55
            self.create_oval(cx - ri, cy - ri, cx + ri, cy + ri, fill="#dc2626", outline="",
                             tags=("incendie",))
            self.create_text(cx, cy - r - 7, text=f"{feu.nom}  {feu.intensite:.0f}",
                             font=("Arial", 8, "bold"), fill="#7c2d12", tags=("incendie",))

    def dessinerRobots(self, l: Sequence[Robot]) -> None:
        self.delete("robot")
        self.delete("trajet")
        if self.afficherTrajets:
            for robot in l:
                self._dessiner_trajet(robot)
        for robot in l:
            self._dessiner_jet(robot)
        for robot in l:
            self._dessiner_robot(robot)

    # ------------------------------------------------------------------ éléments
    def _dessiner_trajet(self, robot: Robot) -> None:
        if robot.chemin is None or robot.chemin.estFini() or \
                robot.etat not in (EtatRobot.EN_ROUTE, EtatRobot.EN_RETOUR):
            return
        points: List[float] = list(self._centre(robot.position))
        for case in robot.chemin.casesRestantes:
            points.extend(self._centre(case))
        if len(points) >= 4:
            self.create_line(*points, fill=COULEUR_TYPE[robot.type], dash=(3, 3), width=1,
                             tags=("trajet",))

    def _dessiner_jet(self, robot: Robot) -> None:
        if robot.etat is EtatRobot.EN_EXTINCTION and robot.mission is not None:
            x1, y1 = self._centre(robot.position)
            x2, y2 = self._centre(robot.mission.incendie.position)
            self.create_line(x1, y1, x2, y2, fill="#22d3ee", width=3, dash=(2, 2),
                             tags=("robot",))

    def _icone(self, chemin: str) -> Optional[tk.PhotoImage]:
        if chemin not in self._icones:
            image = None
            if os.path.isfile(chemin):
                try:
                    image = tk.PhotoImage(file=chemin)
                    facteur = max(1, max(image.width(), image.height()) // 28)
                    if facteur > 1:
                        image = image.subsample(facteur, facteur)
                except tk.TclError:
                    image = None
            self._icones[chemin] = image
        return self._icones[chemin]

    def _dessiner_robot(self, robot: Robot) -> None:
        cx, cy = self._centre(robot.position)
        r = max(5, self._tailleCase * 0.8)
        fond, bord = COULEUR_TYPE[robot.type], COULEUR_ETAT[robot.etat]
        etiquette = ("robot",)
        image = self._icone(robot.icone)
        if image is not None:
            self.create_image(cx, cy, image=image, tags=etiquette)
            self.create_oval(cx - r, cy - r, cx + r, cy + r, outline=bord, width=3, tags=etiquette)
        elif robot.icone == "carre":
            self.create_rectangle(cx - r, cy - r, cx + r, cy + r, fill=fond, outline=bord,
                                  width=3, tags=etiquette)
        elif robot.icone == "triangle":
            self.create_polygon(cx, cy - r * 1.15, cx + r * 1.1, cy + r * 0.9, cx - r * 1.1,
                                cy + r * 0.9, fill=fond, outline=bord, width=3, tags=etiquette)
        elif robot.icone == "losange":
            self.create_polygon(cx, cy - r * 1.2, cx + r * 1.2, cy, cx, cy + r * 1.2,
                                cx - r * 1.2, cy, fill=fond, outline=bord, width=3, tags=etiquette)
        else:
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fond, outline=bord, width=3,
                             tags=etiquette)
        # jauge d'eau
        largeur = r * 2
        y = cy + r + 4
        taux = robot.niveauEau / robot.capaciteEau if robot.capaciteEau else 0
        self.create_rectangle(cx - r, y, cx + r, y + 3, fill="#374151", outline="", tags=etiquette)
        self.create_rectangle(cx - r, y, cx - r + largeur * taux, y + 3, fill="#38bdf8",
                              outline="", tags=etiquette)
        self.create_text(cx, cy - r - 8, text=robot.nom, font=("Arial", 8, "bold"),
                         fill="#111827", tags=etiquette)
