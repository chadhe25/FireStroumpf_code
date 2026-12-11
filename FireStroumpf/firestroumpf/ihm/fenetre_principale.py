"""FenetrePrincipale : fenêtre de l'application (observe le simulateur)."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

from ..carte.position import Position
from ..chemin import ALGORITHMES, AlgorithmeChemin, AStar, Dijkstra
from ..erreurs import ErreurFireStroumpf
from ..robots.profil import ProfilRobot
from ..robots.types import EtatRobot
from ..scenario import charger_scenario, sauver_scenario
from ..simulation import EtatSimulation, ObservateurSimulation, Simulateur
from ..simulation.simulateur import FREQUENCE_BASE
from .dialogue_robot import DialogueRobot
from .horloge_tk import HorlogeTk
from .vue_carte import COULEUR_TYPE, VueCarte

FACTEURS = ("x1", "x2", "x4", "x8")
MODE_AUCUN, MODE_BASE, MODE_INCENDIE = "aucun", "base", "incendie"
_DOSSIER_DONNEES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "data")


class FenetrePrincipale(tk.Tk, ObservateurSimulation):
    """Fenêtre principale : commande le simulateur et se rafraîchit à chaque tick.

    Dialogue avec le moteur uniquement par l'interface :class:`ObservateurSimulation`
    (patron Observateur) : le simulateur ne connaît pas cette classe.
    """

    def __init__(self, algorithme: Optional[AlgorithmeChemin] = None,
                 simulateur: Optional[Simulateur] = None):
        super().__init__()
        self.title("FireStroumpf - Simulateur de robots pompiers")
        self.minsize(1040, 660)
        if simulateur is None:
            simulateur = Simulateur(horloge=HorlogeTk(self, FREQUENCE_BASE), algorithme=algorithme)
        self.simulateur = simulateur
        self.simulateur.abonner(self)
        self._carteAffichee = None
        self._mode = tk.StringVar(value=MODE_AUCUN)
        self._intensite = tk.StringVar(value="60")
        self._vitesse = tk.StringVar(value=FACTEURS[0])
        self._algo = tk.StringVar(value="A*" if isinstance(self.simulateur.algorithme, AStar) else "Dijkstra")
        self._trajets = tk.BooleanVar(value=True)
        self._inverser = tk.BooleanVar(value=False)
        self._statut = tk.StringVar()
        self._survol = tk.StringVar()
        self._construire()
        self.protocol("WM_DELETE_WINDOW", self.quitter)
        self.actualiser()

    # ------------------------------------------------------------------ construction
    def _construire(self) -> None:
        self._construire_menu()
        barre = ttk.Frame(self, padding=(8, 6))
        barre.pack(fill="x")
        self._construire_barre(barre)
        pied = ttk.Frame(self, padding=(8, 2, 8, 6))
        pied.pack(side="bottom", fill="x")
        ttk.Label(pied, textvariable=self._statut).pack(side="left")
        ttk.Label(pied, textvariable=self._survol, foreground="#4b5563").pack(side="right")
        corps = ttk.Frame(self, padding=(8, 0, 8, 4))
        corps.pack(fill="both", expand=True)
        corps.columnconfigure(0, weight=1)
        corps.rowconfigure(0, weight=1)
        zone = ttk.Frame(corps)
        zone.grid(row=0, column=0, sticky="nsew")
        zone.columnconfigure(0, weight=1)
        zone.rowconfigure(0, weight=1)
        self.vue = VueCarte(zone, surClic=self._clic, surClicDroit=self._clic_droit,
                            surSurvol=self._survoler)
        defil_x = ttk.Scrollbar(zone, orient="horizontal", command=self.vue.xview)
        defil_y = ttk.Scrollbar(zone, orient="vertical", command=self.vue.yview)
        self.vue.configure(xscrollcommand=defil_x.set, yscrollcommand=defil_y.set)
        self.vue.grid(row=0, column=0, sticky="nsew")
        defil_y.grid(row=0, column=1, sticky="ns")
        defil_x.grid(row=1, column=0, sticky="ew")
        self._construire_panneau(corps)

    def _construire_menu(self) -> None:
        menu = tk.Menu(self)
        fichier = tk.Menu(menu, tearoff=False)
        fichier.add_command(label="Charger une carte...", command=self.chargerFichier)
        fichier.add_checkbutton(label="Inverser les niveaux de gris (blanc = terrain facile)",
                                variable=self._inverser)
        fichier.add_separator()
        fichier.add_command(label="Ouvrir un scénario...", command=self.chargerScenario)
        fichier.add_command(label="Enregistrer le scénario...", command=self.enregistrerScenario)
        fichier.add_separator()
        fichier.add_command(label="Quitter", command=self.quitter)
        menu.add_cascade(label="Fichier", menu=fichier)
        aide = tk.Menu(menu, tearoff=False)
        aide.add_command(label="Utilisation", command=self._afficher_aide)
        menu.add_cascade(label="Aide", menu=aide)
        self.configure(menu=menu)

    def _construire_barre(self, barre: ttk.Frame) -> None:
        ligne1 = ttk.Frame(barre)
        ligne1.pack(fill="x")
        self.b_carte = ttk.Button(ligne1, text="Charger une carte...", command=self.chargerFichier)
        self.b_scenario = ttk.Button(ligne1, text="Ouvrir un scénario...", command=self.chargerScenario)
        self.b_robot = ttk.Button(ligne1, text="Nouveau robot...", command=self.nouveauRobot)
        for b in (self.b_carte, self.b_scenario, self.b_robot):
            b.pack(side="left", padx=(0, 6))
        ttk.Separator(ligne1, orient="vertical").pack(side="left", fill="y", padx=6)
        ttk.Label(ligne1, text="Clic sur la carte :").pack(side="left", padx=(0, 4))
        self.r_modes = [
            ttk.Radiobutton(ligne1, text="rien", value=MODE_AUCUN, variable=self._mode),
            ttk.Radiobutton(ligne1, text="placer la base", value=MODE_BASE, variable=self._mode),
            ttk.Radiobutton(ligne1, text="placer un incendie", value=MODE_INCENDIE, variable=self._mode),
        ]
        for r in self.r_modes:
            r.pack(side="left", padx=2)
        ttk.Label(ligne1, text="intensité").pack(side="left", padx=(8, 2))
        self.e_intensite = ttk.Spinbox(ligne1, textvariable=self._intensite, from_=5, to=1000,
                                       increment=5, width=6)
        self.e_intensite.pack(side="left")
        ligne2 = ttk.Frame(barre)
        ligne2.pack(fill="x", pady=(6, 0))
        self.b_lancer = ttk.Button(ligne2, text="Lancer", command=self.cliquerLancer)
        self.b_pause = ttk.Button(ligne2, text="Pause", command=self.cliquerPause)
        self.b_arreter = ttk.Button(ligne2, text="Arrêter", command=self.cliquerArreter)
        self.b_reinit = ttk.Button(ligne2, text="Réinitialiser", command=self.cliquerReinitialiser)
        for b in (self.b_lancer, self.b_pause, self.b_arreter, self.b_reinit):
            b.pack(side="left", padx=(0, 6))
        ttk.Separator(ligne2, orient="vertical").pack(side="left", fill="y", padx=6)
        ttk.Label(ligne2, text="Vitesse").pack(side="left", padx=(0, 4))
        self.c_vitesse = ttk.Combobox(ligne2, textvariable=self._vitesse, values=FACTEURS,
                                      state="readonly", width=4)
        self.c_vitesse.pack(side="left")
        self.c_vitesse.bind("<<ComboboxSelected>>",
                            lambda _e: self.reglerVitesse(float(self._vitesse.get()[1:])))
        ttk.Label(ligne2, text="Algorithme").pack(side="left", padx=(14, 4))
        self.c_algo = ttk.Combobox(ligne2, textvariable=self._algo, values=("A*", "Dijkstra"),
                                   state="readonly", width=9)
        self.c_algo.pack(side="left")
        self.c_algo.bind("<<ComboboxSelected>>", lambda _e: self._changer_algorithme())
        ttk.Checkbutton(ligne2, text="Afficher les trajets", variable=self._trajets,
                        command=self._basculer_trajets).pack(side="left", padx=(14, 0))

    def _construire_panneau(self, corps: ttk.Frame) -> None:
        panneau = ttk.Frame(corps, padding=(10, 0, 0, 0))
        panneau.grid(row=0, column=1, sticky="ns")
        ttk.Label(panneau, text="Robots", font=("Arial", 10, "bold")).pack(anchor="w")
        self.arbre_robots = ttk.Treeview(panneau, columns=("nom", "type", "etat", "eau", "pos"),
                                         show="headings", height=8, selectmode="browse")
        for colonne, titre, largeur in (("nom", "Nom", 70), ("type", "Type", 75), ("etat", "État", 100),
                                        ("eau", "Eau", 75), ("pos", "Position", 70)):
            self.arbre_robots.heading(colonne, text=titre)
            self.arbre_robots.column(colonne, width=largeur, anchor="w", stretch=False)
        self.arbre_robots.pack(anchor="w")
        self.b_suppr_robot = ttk.Button(panneau, text="Supprimer le robot sélectionné",
                                        command=self._supprimer_robot)
        self.b_suppr_robot.pack(anchor="w", pady=(3, 10))
        ttk.Label(panneau, text="Incendies", font=("Arial", 10, "bold")).pack(anchor="w")
        self.arbre_feux = ttk.Treeview(panneau, columns=("nom", "pos", "intensite"), show="headings",
                                       height=6, selectmode="browse")
        for colonne, titre, largeur in (("nom", "Feu", 70), ("pos", "Position", 100),
                                        ("intensite", "Intensité", 100)):
            self.arbre_feux.heading(colonne, text=titre)
            self.arbre_feux.column(colonne, width=largeur, anchor="w", stretch=False)
        self.arbre_feux.pack(anchor="w")
        self.b_suppr_feu = ttk.Button(panneau, text="Supprimer l'incendie sélectionné",
                                      command=self._supprimer_incendie)
        self.b_suppr_feu.pack(anchor="w", pady=(3, 10))
        ttk.Label(panneau, text="Légende", font=("Arial", 10, "bold")).pack(anchor="w")
        legende = ttk.Frame(panneau)
        legende.pack(anchor="w")
        for type_robot, couleur in COULEUR_TYPE.items():
            tk.Label(legende, text="■ " + type_robot.value, fg=couleur).pack(anchor="w")
        for etat, nom_couleur in ((EtatRobot.AU_REPOS, "blanc"), (EtatRobot.EN_ROUTE, "jaune"),
                                  (EtatRobot.EN_EXTINCTION, "cyan"), (EtatRobot.EN_RETOUR, "orange")):
            tk.Label(legende, text=f"contour {nom_couleur} : {etat.value.lower()}",
                     fg="#374151").pack(anchor="w")
        ttk.Label(panneau, wraplength=290, foreground="#4b5563",
                  text="Terrain : vert = facile, brun = difficile, ardoise = infranchissable.").pack(
            anchor="w", pady=(6, 0))

    # ------------------------------------------------------------------ commandes (UC)
    def chargerFichier(self, fichier: Optional[str] = None) -> None:
        """UC02 : choisit et charge l'image de la carte."""
        if fichier is None:
            fichier = filedialog.askopenfilename(
                parent=self, title="Choisir l'image de la carte", initialdir=self._dossier("cartes"),
                filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.pgm"), ("Tous les fichiers", "*.*")])
        if fichier:
            self._executer(lambda: self.simulateur.chargerCarte(fichier, inverser=self._inverser.get()))

    def chargerScenario(self, fichier: Optional[str] = None) -> None:
        if fichier is None:
            fichier = filedialog.askopenfilename(
                parent=self, title="Ouvrir un scénario", initialdir=self._dossier("scenarios"),
                filetypes=[("Scénarios JSON", "*.json"), ("Tous les fichiers", "*.*")])
        if fichier:
            if self.simulateur.etat is not EtatSimulation.CONFIGURATION:
                self.simulateur.reinitialiser()
            self._executer(lambda: charger_scenario(self.simulateur, fichier))
            self._inverser.set(self.simulateur.inverser)

    def enregistrerScenario(self, fichier: Optional[str] = None) -> None:
        if fichier is None:
            fichier = filedialog.asksaveasfilename(
                parent=self, title="Enregistrer le scénario", defaultextension=".json",
                initialdir=self._dossier("scenarios"), filetypes=[("Scénarios JSON", "*.json")])
        if fichier:
            self._executer(lambda: sauver_scenario(self.simulateur, fichier))

    def nouveauRobot(self, profil: Optional[ProfilRobot] = None) -> None:
        """UC05 : ouvre le dialogue de profil puis crée le robot à la base."""
        if profil is None:
            dialogue = DialogueRobot(self, nomParDefaut=f"R{len(self.simulateur.robots) + 1}")
            profil = dialogue.saisirProfil()
            if profil is None:
                return
        self._executer(lambda: self.simulateur.ajouterRobot(profil))

    def cliquerLancer(self) -> None:
        self._executer(self.simulateur.lancer)

    def cliquerPause(self) -> None:
        if self.simulateur.etat is EtatSimulation.EN_COURS:
            self._executer(self.simulateur.mettreEnPause)
        elif self.simulateur.etat is EtatSimulation.EN_PAUSE:
            self._executer(self.simulateur.reprendre)

    def cliquerArreter(self) -> None:
        self._executer(self.simulateur.arreter)

    def cliquerReinitialiser(self) -> None:
        self._executer(self.simulateur.reinitialiser)

    def reglerVitesse(self, facteur: float) -> None:
        """UC07 : modifie la fréquence de l'horloge."""
        self._vitesse.set(f"x{facteur:g}")
        self._executer(lambda: self.simulateur.accelerer(facteur))

    def quitter(self) -> None:
        self.simulateur.horloge.arreter()
        self.destroy()

    # ------------------------------------------------------------------ Observateur
    def actualiser(self) -> None:
        sim = self.simulateur
        if sim.carte is not self._carteAffichee:
            self._carteAffichee = sim.carte
            self.vue.dessinerCarte(sim.carte)
        self.vue.dessinerBase(sim.base)
        self.vue.dessinerIncendies(sim.incendies)
        self.vue.dessinerRobots(sim.robots)
        self._remplir_listes()
        self._maj_boutons()
        actifs = sum(1 for f in sim.incendies if not f.estEteint())
        self._statut.set(f"{sim.etat.value}  |  tick {sim.numeroTick}  |  vitesse x{sim.facteurVitesse:g}"
                         f"  |  {sim.algorithme.nom}  |  incendies actifs : {actifs}/{len(sim.incendies)}")

    def afficherFin(self) -> None:
        bilan = self.simulateur.bilan()
        lignes = [f"Fin de la simulation au tick {bilan['ticks']} : {bilan['raison']}.",
                  f"Incendies éteints : {bilan['incendiesEteints']}/{bilan['incendies']}", ""]
        for r in bilan["robots"]:
            lignes.append(f"{r['nom']} ({r['type'].lower()}) : {r['missions']} mission(s), "
                          f"{r['eauVersee']} d'eau versée, {r['casesParcourues']} cases parcourues")
        self.afficherInfo("Bilan de la simulation", "\n".join(lignes))

    # ------------------------------------------------------------------ messages (redéfinissables)
    def afficherErreur(self, message: str) -> None:
        messagebox.showerror("FireStroumpf", message, parent=self)

    def afficherInfo(self, titre: str, message: str) -> None:
        messagebox.showinfo(titre, message, parent=self)

    # ------------------------------------------------------------------ interne
    def _executer(self, action: Callable[[], object]) -> bool:
        """Exécute une commande ; les erreurs métier deviennent des messages à l'utilisateur."""
        try:
            action()
            return True
        except ErreurFireStroumpf as exc:
            self.afficherErreur(str(exc))
        except ValueError as exc:
            self.afficherErreur(str(exc))
        return False

    def _clic(self, p: Position) -> None:
        mode = self._mode.get()
        if mode == MODE_BASE:
            self._executer(lambda: self.simulateur.positionnerBase(p))
        elif mode == MODE_INCENDIE:
            try:
                intensite = float(self._intensite.get().replace(",", "."))
            except ValueError:
                self.afficherErreur("L'intensité de l'incendie doit être un nombre.")
                return
            self._executer(lambda: self.simulateur.ajouterIncendie(p, intensite))

    def _clic_droit(self, p: Position) -> None:
        """Clic droit : retire l'incendie de la case (en configuration)."""
        if self.simulateur.etat is EtatSimulation.CONFIGURATION:
            self._executer(lambda: self.simulateur.supprimerIncendie(p))

    def _survoler(self, p: Optional[Position]) -> None:
        carte = self.simulateur.carte
        if p is None or carte is None:
            self._survol.set("")
            return
        case = carte.getCase(p)
        nature = "infranchissable" if not case.estFranchissable() else f"difficulté {case.difficulte}"
        self._survol.set(f"case {p} : {nature}")

    def _supprimer_robot(self) -> None:
        selection = self.arbre_robots.selection()
        if selection:
            robot = self.simulateur.robots[int(selection[0])]
            self._executer(lambda: self.simulateur.supprimerRobot(robot))

    def _supprimer_incendie(self) -> None:
        selection = self.arbre_feux.selection()
        if selection:
            feu = self.simulateur.incendies[int(selection[0])]
            self._executer(lambda: self.simulateur.supprimerIncendie(feu.position))

    def _changer_algorithme(self) -> None:
        classe = Dijkstra if self._algo.get() == "Dijkstra" else AStar
        if not self._executer(lambda: self.simulateur.setAlgorithme(classe())):
            self._algo.set("A*" if isinstance(self.simulateur.algorithme, AStar) else "Dijkstra")

    def _basculer_trajets(self) -> None:
        self.vue.afficherTrajets = self._trajets.get()
        self.actualiser()

    def _remplir_listes(self) -> None:
        sim = self.simulateur
        for arbre, lignes in (
                (self.arbre_robots, [(r.nom, r.type.value, r.etat.value,
                                      f"{r.niveauEau:.0f}/{r.capaciteEau:.0f}",
                                      f"{r.position.x},{r.position.y}") for r in sim.robots]),
                (self.arbre_feux, [(f.nom, f"{f.position.x},{f.position.y}",
                                    "éteint" if f.estEteint() else f"{f.intensite:.0f}/{f.intensiteInitiale:.0f}")
                                   for f in sim.incendies])):
            selection = arbre.selection()
            arbre.delete(*arbre.get_children())
            for i, valeurs in enumerate(lignes):
                arbre.insert("", "end", iid=str(i), values=valeurs)
            for iid in selection:
                if arbre.exists(iid):
                    arbre.selection_set(iid)

    def _maj_boutons(self) -> None:
        etat = self.simulateur.etat
        config = etat is EtatSimulation.CONFIGURATION

        def activer(bouton, actif: bool) -> None:
            bouton.state(["!disabled"] if actif else ["disabled"])

        for bouton in (self.b_carte, self.b_scenario, self.b_robot, self.b_suppr_robot,
                       self.b_suppr_feu, self.c_algo, self.e_intensite, *self.r_modes):
            activer(bouton, config)
        activer(self.b_lancer, config)
        activer(self.b_pause, etat in (EtatSimulation.EN_COURS, EtatSimulation.EN_PAUSE))
        self.b_pause.configure(text="Reprendre" if etat is EtatSimulation.EN_PAUSE else "Pause")
        activer(self.b_arreter, etat in (EtatSimulation.EN_COURS, EtatSimulation.EN_PAUSE))
        activer(self.b_reinit, not config)
        if not config:
            self._mode.set(MODE_AUCUN)

    def _dossier(self, sous_dossier: str) -> str:
        dossier = os.path.join(_DOSSIER_DONNEES, sous_dossier)
        return dossier if os.path.isdir(dossier) else os.getcwd()

    def _afficher_aide(self) -> None:
        self.afficherInfo("Utilisation", (
            "1. Chargez une carte (Fichier > Charger une carte) ou ouvrez un scénario.\n"
            "2. Choisissez « placer la base » puis cliquez sur la carte.\n"
            "3. Ajoutez des robots (Nouveau robot...).\n"
            "4. Choisissez « placer un incendie », réglez l'intensité et cliquez sur la carte "
            "(clic droit sur un feu : le retirer).\n"
            "5. Lancez la simulation ; Pause, Arrêter, Réinitialiser et la vitesse (x1 à x8) "
            "sont disponibles en cours de route."))
