# FireStroumpf - Simulateur de robots pompiers

Prototype Python du mini-projet UML « Robots pompiers » (TER) : une équipe de robots
pompiers, pilotée par un **manager** central, éteint des incendies repérés sur une carte
fournie par un drone. Le programme se lance avec une interface graphique (Tkinter) ou en
ligne de commande.

![Interface du simulateur en cours de simulation](docs/capture_interface.png)

## Sommaire

1. [Périmètre couvert](#1-périmètre-couvert)
2. [Prérequis](#2-prérequis)
3. [Installation et lancement](#3-installation-et-lancement)
4. [Utiliser l'interface graphique](#4-utiliser-linterface-graphique)
5. [Mode console](#5-mode-console)
6. [Cartes et scénarios](#6-cartes-et-scénarios)
7. [Règles de la simulation](#7-règles-de-la-simulation)
8. [Architecture et lien avec le modèle UML](#8-architecture-et-lien-avec-le-modèle-uml)
9. [Tests](#9-tests)
10. [Limites et parties non couvertes](#10-limites-et-parties-non-couvertes)
11. [Dépannage](#11-dépannage)

---

## 1. Périmètre couvert

Le sujet autorise un prototype partiel et demande de l'indiquer : voici l'état exact.
**Les 12 cas d'utilisation du modèle UML sont réalisés.**

| UC | Cas d'utilisation | Réalisé | Où le trouver |
|----|-------------------|:------:|---------------|
| UC01 | Lancer la simulation | oui | bouton *Lancer* / `--console` |
| UC02 | Charger une carte | oui | *Charger une carte...* (image en niveaux de gris) |
| UC03 | Placer la base et les robots | oui | mode « placer la base » + *Nouveau robot...* |
| UC04 | Placer les incendies | oui | mode « placer un incendie » (intensité réglable) |
| UC05 | Définir le profil d'un robot | oui | dialogue *Nouveau robot* (nom, type, vitesse, réservoir, puissance, icône) |
| UC06 | Mettre en pause / arrêter | oui | boutons *Pause* / *Reprendre* / *Arrêter* |
| UC07 | Accélérer la simulation | oui | sélecteur de vitesse x1, x2, x4, x8 |
| UC08 | Réinitialiser la simulation | oui | bouton *Réinitialiser* |
| UC09 | Visualiser la simulation | oui | carte, base, robots, trajets et incendies redessinés à chaque tick |
| UC10 | Affecter les incendies aux robots | oui | protocole manager-robots (voir §7) |
| UC11 | Calculer le plus court chemin | oui | **A\*** et **Dijkstra**, au choix |
| UC12 | Éteindre les incendies | oui | extinction depuis une case adjacente, retour et remplissage à la base |

Ce qui est **volontairement simplifié ou absent** est listé au [§10](#10-limites-et-parties-non-couvertes).

## 2. Prérequis

* **Python 3.9 ou plus récent** (le code a été testé avec Python 3.11, 3.12 et 3.13).
* **Tkinter** pour l'interface graphique. Il est fourni avec Python sous Windows et macOS
  (python.org). Sous Linux : `sudo apt install python3-tk`.
* **Pillow** pour lire les images de cartes (`pip install -r requirements.txt`).

Le mode console, le moteur de simulation et les tests n'ont pas besoin de Tkinter.

## 3. Installation et lancement

Depuis le dossier du projet (celui qui contient ce fichier) :

**Windows (PowerShell ou invite de commandes)**

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

`python main.py` ouvre l'interface graphique (équivalent : `python -m firestroumpf`).
Un scénario peut être chargé directement :

```bash
python main.py --scenario data/scenarios/demo_2robots_2feux.json
```

Toutes les options :

| Option | Effet |
|--------|-------|
| `--scenario FICHIER.json` | ouvre l'interface avec ce scénario déjà chargé |
| `--console FICHIER.json` | simule sans interface graphique et affiche le bilan |
| `--algo {astar,dijkstra}` | algorithme de plus court chemin (défaut : `astar`) |
| `--max-ticks N` | console : arrêt de sécurité après N ticks (défaut : 20000) |
| `--pas N` | console : affiche l'état tous les N ticks (défaut : 10) |
| `--silencieux` | console : n'affiche que le bilan final |
| `--trace-protocole` | console : affiche le dialogue manager <-> robots à chaque tick |
| `--temps-reel` / `--frequence HZ` | console : respecte la cadence de l'horloge (défaut : 4 ticks/s) |
| `--version`, `--help` | version, aide |

## 4. Utiliser l'interface graphique

La démarche suit le scénario du sujet.

1. **Charger une carte** : *Fichier > Charger une carte...* (ou le bouton). Les images de
   `data/cartes/` sont fournies. Pour un scénario déjà prêt : *Ouvrir un scénario...*.
2. **Placer la base** : choisir « placer la base » dans *Clic sur la carte*, puis cliquer
   sur une case franchissable. La base est unique ; la déplacer ramène les robots dessus.
3. **Ajouter des robots** : *Nouveau robot...*. Changer le type propose les valeurs usuelles
   (vitesse, réservoir, puissance, icône), toutes modifiables. Les robots naissent à la base.
4. **Placer des incendies** : choisir « placer un incendie », régler l'**intensité** (quantité
   d'eau nécessaire pour l'éteindre) et cliquer. Clic droit sur un feu : le retirer.
5. **Lancer**, puis suivre les robots. *Pause / Reprendre*, *Arrêter*, *Réinitialiser* et la
   **vitesse** (x1 à x8) restent disponibles. À la fin, un bilan s'affiche.

Lecture de l'écran :

* **Terrain** : vert clair = facile, brun = difficile, ardoise = infranchissable.
* **Robots** : couleur = type (bleu chenilles, vert pattes, violet roues), forme = icône,
  **contour** = état (blanc au repos, jaune en route, cyan en extinction, orange en retour),
  petite jauge bleue = niveau d'eau. Le trajet restant est tracé en pointillés (case à
  cocher *Afficher les trajets*).
* **Incendies** : disque orange dont la taille suit l'intensité restante ; gris une fois éteint.
  Un jet cyan relie le robot au feu pendant l'extinction.
* Survoler une case affiche sa difficulté dans la barre d'état.

La configuration (carte, base, robots, incendies) n'est modifiable qu'**avant** le lancement ;
*Réinitialiser* la rend éditable. *Fichier > Enregistrer le scénario...* sauvegarde la
configuration courante.

## 5. Mode console

Utile pour comparer des algorithmes, automatiser des essais ou observer le protocole :

```bash
python main.py --console data/scenarios/foret_equipe.json --pas 25
python main.py --console data/scenarios/demo_2robots_2feux.json --trace-protocole --silencieux
```

La seconde commande affiche, tick par tick, le dialogue du diagramme de séquence détaillé :

```
      [t=001] manager -> r1 : recevoirProposition(f1)
      [t=001] r1 -> manager : offre(d=69.3)
      [t=001] manager -> r2 : recevoirProposition(f1)
      [t=001] r2 -> manager : offre(d=46.5)
      [t=001] manager -> r1 : recevoirProposition(f2)
      ...
      [t=001] manager -> r1 : accepterMission(f1)
      [t=001] manager -> r2 : accepterMission(f2)
```

Le code de sortie vaut 0 si tous les feux sont éteints, 1 sinon, 2 en cas d'erreur.
La simulation est **déterministe** : les mêmes données donnent exactement le même résultat
(les égalités de distance sont départagées par un générateur à graine fixe).

## 6. Cartes et scénarios

### Cartes

Une carte est une **image** ; chaque pixel devient une case. Le niveau de gris est la
**difficulté du terrain** :

| Niveau de gris | Signification |
|----------------|---------------|
| 0 (noir) | terrain dégagé |
| 1 à 254 | de plus en plus difficile |
| 255 (blanc) | **infranchissable** (lac, mur, falaise...) |

Si votre image suit la convention inverse, cochez *Inverser les niveaux de gris* dans le menu
*Fichier* avant de la charger (ou `"inverser": true` dans un scénario).
Les images dont le plus grand côté dépasse **150 cases** sont réduites par blocs ; un bloc
contenant un obstacle reste un obstacle, donc un mur fin n'est jamais « traversable » après
réduction. Formats : tout ce que lit Pillow (PNG, JPEG, BMP, GIF...) ; le PGM est lu même sans
Pillow.

Cartes fournies dans `data/cartes/` (régénérables avec `python tools/generer_cartes.py`) :

| Fichier | Taille | Particularités |
|---------|--------|----------------|
| `plaine.png` | 80x60 | terrain facile, un lac, quelques rochers |
| `foret.png` | 100x80 | difficulté moyenne, rivière franchissable par deux gués |
| `montagne.png` | 120x90 | relief difficile, deux crêtes percées de cols |

### Scénarios

Un scénario (`data/scenarios/*.json`) décrit une configuration complète. Le chemin de la carte
est relatif au fichier JSON.

```json
{
  "carte": "../cartes/plaine.png",
  "inverser": false,
  "base": [8, 8],
  "robots": [
    {"nom": "r1", "type": "CHENILLES", "vitesseMoyenne": 1.0,
     "capaciteEau": 200, "puissanceExtinction": 8, "icone": "carre"}
  ],
  "incendies": [ {"position": [62, 42], "intensite": 80} ]
}
```

Types : `CHENILLES`, `PATTES`, `ROUES`. Icônes : `cercle`, `carre`, `triangle`, `losange`, ou le
chemin d'une image GIF/PNG. Scénarios fournis :

| Fichier | Contenu |
|---------|---------|
| `demo_2robots_2feux.json` | le scénario du diagramme de séquence détaillé : 2 robots, 2 feux |
| `foret_equipe.json` | 4 robots (3 types), 4 feux de part et d'autre de la rivière |
| `montagne_secours.json` | 3 robots, 3 feux, passage obligé par les cols |

## 7. Règles de la simulation

**Horloge et ticks.** L'horloge émet des ticks réguliers (4 par seconde à la vitesse x1 ; les
facteurs x2, x4, x8 multiplient la fréquence). À chaque tick : le manager est sollicité, puis
chaque robot évolue selon sa machine à états. La simulation s'arrête quand tous les feux sont
éteints, ou sur demande.

**Déplacement.** Les robots se déplacent dans les 8 directions (la diagonale coûte racine de 2
et ne peut pas « couper » le coin d'un obstacle). Entrer dans une case de difficulté `d`
(`delta = d/255`) coûte, en ticks :

| Type | Coût par case | Profil |
|------|---------------|--------|
| Chenilles | `(1 + 0,6 x delta) / vitesse` | passe partout, grand réservoir, lent |
| Pattes | `(1 + 0,15 x delta) / vitesse` | presque insensible au terrain, petit réservoir |
| Roues | `(1 + 6 x delta) / vitesse` | le plus rapide en plaine, très gêné en terrain difficile |

Chaque tick donne une unité de temps au robot ; il franchit une case dès que son temps cumulé
couvre le coût de celle-ci (un robot rapide peut donc avancer de plusieurs cases par tick).

**Protocole manager-robots (UC10).** À chaque tick, pour chaque incendie actif :

1. le manager **propose** l'incendie à chaque robot ;
2. un robot **occupé** (en route ou en extinction) ou sans eau **refuse** ; les autres calculent
   leur plus court chemin jusqu'à une case adjacente au feu et **renvoient** son coût (la
   « distance ») ; un robot qui rentre à la base peut donc recevoir une nouvelle mission ;
3. le manager applique la **stratégie** « robot le plus proche » (les offres sont triées par
   distance ; un robot n'est retenu qu'une fois, égalités départagées arbitrairement) puis fait
   **accepter** la mission aux robots choisis.

Plusieurs robots peuvent se partager un incendie : le protocole est rejoué à chaque tick, et un
feu reste « à pourvoir » tant que l'eau transportée par les robots déjà en mission sur lui ne
suffit pas à l'éteindre (pas de renfort inutile).

**Machine à états du robot.**

```
Disponible { AU_REPOS, EN_RETOUR }         Occupé { EN_ROUTE, EN_EXTINCTION }

AU_REPOS ---accepterMission--> EN_ROUTE       EN_RETOUR ---accepterMission--> EN_ROUTE
EN_ROUTE ---tick [adjacent au feu]--> EN_EXTINCTION
Occupé   ---tick [feu éteint ou réservoir vide]--> EN_RETOUR   (calcul du chemin vers la base)
EN_RETOUR ---tick [position = base]--> AU_REPOS                (réservoir rempli)
```

**Extinction.** Robot adjacent au feu : à chaque tick il verse `min(puissance, eau restante,
intensité du feu)`. La durée dépend donc de la puissance du feu. Réservoir vide : retour à la
base pour se remplir, le feu reste actif et sera repris par un autre robot (ou le même).

**Cycle de vie du simulateur.** `CONFIGURATION -> EN_COURS <-> EN_PAUSE -> TERMINEE`, puis
*Réinitialiser* ramène à `CONFIGURATION` avec le scénario initial.

## 8. Architecture et lien avec le modèle UML

Le code reprend l'organisation du *Modèle d'analyse* : un paquetage Python par paquetage
logique du diagramme de classes, et **les noms de classes, d'attributs et d'opérations du modèle
UML** (par exemple `recevoirProposition`, `accepterMission`, `affecterIncendies`), ce qui
garde la traçabilité entre conception et code.

```
main.py                      lanceur
firestroumpf/
  cli.py, __main__.py        lignes de commande
  scenario.py                chargement / enregistrement des scénarios JSON
  erreurs.py                 exceptions métier (messages d'erreur des UC)
  carte/                     Carte, Case, Position, Base, Incendie, LecteurCarte
  chemin/                    AlgorithmeChemin, AStar, Dijkstra, Chemin
  robots/                    Robot (+ Chenilles, Pattes, Roues), ProfilRobot, FabriqueRobot, Mission
  affectation/               Manager, StrategieAffectation, StrategiePlusProche, Offre
  simulation/                Simulateur, Horloge, ObservateurHorloge, ObservateurSimulation, EtatSimulation
  ihm/                       FenetrePrincipale, VueCarte, DialogueRobot (Tkinter)
data/cartes/  data/scenarios/   cartes PNG et scénarios d'exemple
tools/generer_cartes.py      génère les cartes d'exemple
tests/                       tests unitaires et d'intégration
docs/                        capture d'écran
```

Patrons de conception du modèle : **Observateur** (le moteur ignore l'interface :
`ObservateurSimulation`, `ObservateurHorloge`), **Stratégie** (`StrategieAffectation`,
`AlgorithmeChemin`, échangeables à chaud), **Fabrique** (`FabriqueRobot`).

Le paquetage `ihm` est le seul à dépendre de Tkinter. L'interface utilise `HorlogeTk`, une horloge
pilotée par la boucle d'événements de Tkinter (aucun thread, donc aucun accès concurrent à
l'affichage) ; la console et les tests utilisent `HorlogeManuelle` ou `Horloge` (thread).

### Écarts et ajouts par rapport au diagramme de classes

Le code ajoute quelques éléments que la conception préliminaire ne détaillait pas :

* `AlgorithmeChemin.plusCourtChemin(..., adjacent=False)` : option pour s'arrêter sur une case
  *voisine* de la destination (un robot éteint un feu depuis une case adjacente) ;
* `Chemin` : mémorise sa progression (`prochaineCase`, `coutProchaineCase`, `consommer`) ;
* `Offre` porte aussi le robot, l'incendie et le chemin ; sa `distance` est le coût du chemin ;
* `Robot.rattacher`, `recharger`, `coutMinimal` ; `Simulateur.abonner`, `setAlgorithme`,
  `supprimerRobot`, `supprimerIncendie`, `bilan` ;
* `HorlogeManuelle`, `HorlogeTk` (variantes de `Horloge`) ;
* `scenario.py` : enregistrement et chargement de scénarios (hors modèle UML) ;
* `ProfilRobot.icone` accepte aussi le chemin d'une image.

## 9. Tests

```bash
python -m unittest discover -s tests          # tous les tests
python -m unittest tests.test_robots -v       # un module, en détail
```

147 tests, sans dépendance supplémentaire. Ils couvrent la lecture des cartes (dont la
réduction qui préserve les obstacles), A\* et Dijkstra (mêmes coûts sur des cartes aléatoires),
chaque transition de la machine à états du robot, le protocole et la stratégie du manager, le
cycle de vie du simulateur, l'horloge temps réel, les scénarios fournis (ils doivent tous se
terminer, de façon déterministe), la ligne de commande et l'interface graphique (clics,
dialogue, boutons, simulation complète). Les tests d'interface sont ignorés automatiquement
s'il n'y a pas de Tkinter ou pas d'écran ; ceux qui lisent des PNG, s'il n'y a pas Pillow.

## 10. Limites et parties non couvertes

* **Drone** : l'acteur Drone n'est représenté que par le fichier image de la carte ; il n'y a
  pas de mise à jour de la carte pendant la simulation.
* **Une seule base**, et une seule stratégie de répartition fournie (robot le plus proche) ;
  l'interface `StrategieAffectation` permet d'en ajouter.
* **Pas de collisions** : plusieurs robots peuvent occuper la même case, et traverser une case en
  feu ; les incendies n'évoluent pas (pas de propagation).
* **Incendie inaccessible** (entouré d'obstacles) : aucun robot ne propose de chemin, le feu reste
  actif et la simulation ne se termine pas d'elle-même (utiliser *Arrêter*, ou `--max-ticks` en
  console).
* **Carte** : pas d'édition de la carte dans l'application ; les images sont réduites à 150 cases
  de côté au maximum.
* Les profils de robots ne sont mémorisés que dans les scénarios enregistrés (pas de
  bibliothèque de profils).
* Les paramètres de simulation (coûts de terrain, vitesses et réservoirs par défaut) sont des
  choix de modélisation raisonnables, pas des valeurs issues du sujet.

## 11. Dépannage

| Symptôme | Cause et solution |
|----------|-------------------|
| `No module named 'tkinter'` / « Impossible de charger l'interface graphique » | Tkinter absent : `sudo apt install python3-tk` (Linux), ou réinstaller Python depuis python.org en cochant *tcl/tk* (Windows). `--console` fonctionne sans. |
| `Format non supporté sans Pillow` | `pip install -r requirements.txt` |
| « Fichier illisible ou format non supporté » | l'image est corrompue ou d'un format inconnu : ré-enregistrer en PNG. |
| « Placement refusé : la case est infranchissable » | cliquer sur une case non blanche (255). Si votre carte est « à l'envers », cocher *Inverser les niveaux de gris*. |
| « Scénario incomplet : il manque ... » | une carte, la base, au moins un robot et un incendie sont nécessaires pour lancer. |
| Un robot reste à la base | normal si un autre robot transporte déjà assez d'eau pour le feu (pas de renfort inutile). Si aucun robot ne part, le feu est peut-être inaccessible : vérifier qu'un chemin de cases franchissables le relie à la base. |
| `python` non reconnu sous Windows | utiliser `py` à la place, ou cocher *Add Python to PATH* à l'installation. |
