"""DialogueRobot : boîte de dialogue de création d'un robot (UC05)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Optional

from ..erreurs import ErreurProfil
from ..robots.profil import ICONES, ProfilRobot
from ..robots.types import TypeRobot


class DialogueRobot(tk.Toplevel):
    """Saisie du profil d'un robot : nom, type, vitesse, réservoir, puissance, icône."""

    def __init__(self, parent, nomParDefaut: str = "Robot", profilInitial: Optional[ProfilRobot] = None):
        super().__init__(parent)
        self.title("Nouveau robot")
        self.resizable(False, False)
        self.transient(parent)
        self._profil: Optional[ProfilRobot] = None
        initial = profilInitial or ProfilRobot.parDefaut(TypeRobot.CHENILLES, nomParDefaut)
        self.nom = tk.StringVar(value=initial.nom or nomParDefaut)
        self.type = tk.StringVar(value=initial.type.value)
        self.vitesse = tk.StringVar(value=f"{initial.vitesseMoyenne:g}")
        self.capacite = tk.StringVar(value=f"{initial.capaciteEau:g}")
        self.puissance = tk.StringVar(value=f"{initial.puissanceExtinction:g}")
        self.icone = tk.StringVar(value=initial.icone)
        self.erreur = tk.StringVar()
        self._construire()
        self.bind("<Return>", lambda _e: self._ok())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _construire(self) -> None:
        cadre = ttk.Frame(self, padding=12)
        cadre.grid(sticky="nsew")
        lignes = (("Nom", ttk.Entry(cadre, textvariable=self.nom, width=24)),
                  ("Type", ttk.Combobox(cadre, textvariable=self.type, state="readonly", width=22,
                                        values=[t.value for t in TypeRobot])),
                  ("Vitesse moyenne (cases/tick)", ttk.Spinbox(cadre, textvariable=self.vitesse, from_=0.1,
                                                              to=10, increment=0.1, width=10)),
                  ("Réservoir (unités d'eau)", ttk.Spinbox(cadre, textvariable=self.capacite, from_=1,
                                                          to=1000, increment=10, width=10)),
                  ("Puissance (eau/tick)", ttk.Spinbox(cadre, textvariable=self.puissance, from_=0.5,
                                                      to=100, increment=0.5, width=10)),
                  ("Icône", ttk.Combobox(cadre, textvariable=self.icone, width=22,
                                         values=list(ICONES))))
        for i, (libelle, champ) in enumerate(lignes):
            ttk.Label(cadre, text=libelle).grid(row=i, column=0, sticky="w", pady=3, padx=(0, 10))
            champ.grid(row=i, column=1, sticky="w", pady=3)
        self._champ_type = lignes[1][1]
        self._champ_type.bind("<<ComboboxSelected>>", lambda _e: self._appliquer_defauts())
        ttk.Label(cadre, textvariable=self.erreur, foreground="#b91c1c", wraplength=320).grid(
            row=len(lignes), column=0, columnspan=2, sticky="w", pady=(6, 0))
        boutons = ttk.Frame(cadre)
        boutons.grid(row=len(lignes) + 1, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(boutons, text="Annuler", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(boutons, text="Créer le robot", command=self._ok).pack(side="right")

    def _type_choisi(self) -> TypeRobot:
        return TypeRobot.depuisTexte(self.type.get())

    def _appliquer_defauts(self) -> None:
        """Propose les valeurs usuelles du type choisi (modifiables ensuite)."""
        defauts = ProfilRobot.parDefaut(self._type_choisi())
        self.vitesse.set(f"{defauts.vitesseMoyenne:g}")
        self.capacite.set(f"{defauts.capaciteEau:g}")
        self.puissance.set(f"{defauts.puissanceExtinction:g}")
        self.icone.set(defauts.icone)

    @staticmethod
    def _nombre(texte: str, libelle: str) -> float:
        try:
            return float(texte.strip().replace(",", "."))
        except ValueError:
            raise ErreurProfil(f"{libelle} doit être un nombre.") from None

    def valider(self) -> bool:
        """Construit et contrôle le profil ; affiche l'erreur dans la boîte sinon."""
        try:
            profil = ProfilRobot(
                nom=self.nom.get().strip(), type=self._type_choisi(),
                vitesseMoyenne=self._nombre(self.vitesse.get(), "La vitesse moyenne"),
                capaciteEau=self._nombre(self.capacite.get(), "La capacité du réservoir"),
                puissanceExtinction=self._nombre(self.puissance.get(), "La puissance d'extinction"),
                icone=self.icone.get().strip())
            profil.valider()
        except ErreurProfil as exc:
            self.erreur.set(str(exc))
            return False
        self.erreur.set("")
        self._profil = profil
        return True

    def _ok(self) -> None:
        if self.valider():
            self.destroy()

    def saisirProfil(self) -> Optional[ProfilRobot]:
        """Affiche la boîte (modale) ; renvoie le profil validé, ou ``None`` si annulé."""
        self.grab_set()
        self.focus_set()
        self.wait_window(self)
        return self._profil
