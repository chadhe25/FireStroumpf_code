"""Exceptions métier du simulateur.

Chaque exception correspond à un « message d'erreur » prévu dans les
alternatives des cas d'utilisation (fichier illisible, case infranchissable,
préconditions non remplies, champ de profil invalide...).
"""


class ErreurFireStroumpf(Exception):
    """Classe de base de toutes les erreurs métier."""


class ErreurCarte(ErreurFireStroumpf):
    """UC02 : fichier de carte illisible ou format non supporté."""


class ErreurPlacement(ErreurFireStroumpf):
    """UC03/UC04 : placement refusé (hors carte, infranchissable, case occupée)."""


class ErreurEtat(ErreurFireStroumpf):
    """Opération impossible dans l'état courant, ou scénario incomplet (UC01)."""


class ErreurProfil(ErreurFireStroumpf):
    """UC05 : profil de robot invalide (champ manquant ou valeur négative)."""


class ErreurScenario(ErreurFireStroumpf):
    """Fichier de scénario illisible ou incohérent."""
