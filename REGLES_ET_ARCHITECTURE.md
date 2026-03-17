# Age of Conan — Règles du jeu & Architecture du code

> Simulation Python du jeu de plateau **Age of Conan: The Strategy Board Game**
> (Fantasy Flight Games / Nexus Editrice)
> Mode Solo : Joueur Humain vs Intelligence Artificielle

---

## Table des matières

1. [Aperçu général](#1-aperçu-général)
2. [Les Royaumes](#2-les-royaumes)
3. [Le Plateau — Hyboria](#3-le-plateau--hyboria)
4. [Les Dés](#4-les-dés)
5. [Structure d'un tour (Année)](#5-structure-dun-tour-année)
   - [Phase 1 — Événement](#phase-1--événement)
   - [Phase 2 — Mouvement de Conan](#phase-2--mouvement-de-conan)
   - [Phase 3 — Actions des Royaumes](#phase-3--actions-des-royaumes)
   - [Phase 4 — Décompte de fin d'année](#phase-4--décompte-de-fin-dannée)
6. [Les Actions en détail](#6-les-actions-en-détail)
7. [Conan](#7-conan)
8. [Les Cartes](#8-les-cartes)
9. [Conditions de victoire](#9-conditions-de-victoire)
10. [Intelligence Artificielle](#10-intelligence-artificielle)
11. [Architecture du code](#11-architecture-du-code)
12. [Flux d'exécution](#12-flux-dexécution)
13. [Guide d'extension](#13-guide-dextension)

---

## 1. Aperçu général

**Age of Conan** est un jeu de stratégie sur plateau situé dans l'univers barbare
d'**Hyboria**, créé par Robert E. Howard. Les joueurs dirigent de puissants royaumes
qui s'affrontent pour la domination territoriale, l'influence politique et la
puissance magique — pendant que **Conan le Cimmérien** traverse le continent,
modifiant l'équilibre des forces à chaque étape de ses aventures.

### Objectif

Accumuler le plus de **Points de Victoire (PV)** à la fin de la **4e Année**
(quatrième tour de jeu). Les PV proviennent du contrôle des provinces, de la
richesse accumulée, des alliances avec Conan et des effets de cartes.

### Format du mode Solo

| Paramètre | Valeur |
|-----------|--------|
| Joueurs | 1 humain + 1 adversaire IA |
| Durée | 4 Années (tours) |
| Royaumes disponibles | Aquilonie, Némédie, Ophir, Stygie |
| Provinces sur le plateau | 20 |

---

## 2. Les Royaumes

Chaque royaume possède une **capacité spéciale passive** et une **distribution de dés unique**.

### Aquilonie (Or/Jaune)

- **Capitale :** Tarantia (cité, 3 PV)
- **Capacité :** Maîtrise militaire — +1 Épée sur toute attaque lancée depuis une
  province de type **Plaine**
- **Profil de dés :** Orienté Épées et Couronnes, avec un Conan
- **Style de jeu :** Conquête militaire agressive, contrôle territorial

### Némédie (Bleu)

- **Capitale :** Belverus (cité, 3 PV)
- **Capacité :** Réseau d'espionnage — chaque Couronne compte comme 2 actions
  d'intrigue
- **Profil de dés :** Prédominance de Couronnes
- **Style de jeu :** Intrigue, manipulation des cartes, déstabilisation adverse

### Ophir (Vert)

- **Capitale :** Ianthe (cité, 3 PV)
- **Capacité :** Richesse marchande — chaque Étoile rapporte 2 Or (au lieu de 1)
- **Profil de dés :** Équilibré, riche en Étoiles
- **Style de jeu :** Accumulation d'or, victoire économique

### Stygie (Rouge)

- **Capitale :** Luxur (cité, 3 PV)
- **Capacité :** Sorcellerie ancienne — accès aux faces Serpent (sorts d'élite) et
  double efficacité des Crânes
- **Profil de dés :** Crânes et Serpents, peu d'Épées
- **Style de jeu :** Manipulation magique, contrôle indirect, sacrifice rituel

---

## 3. Le Plateau — Hyboria

Le plateau représente **20 provinces** réparties en 4 régions thématiques,
disposées sur une grille de 5 colonnes × 4 lignes.

### Types de terrain et effets

| Terrain | Provinces | Effet en jeu |
|---------|-----------|--------------|
| Plaine | Tarantia, Poitain, Belverus, Numalia, Ianthe... | Bonus Aquilonie (+1 Épée) |
| Forêt | Gunderland, Phalander | Retrait de troupes lors des raids pictistes |
| Montagne | Tauran, Delmia, Anakia | Défense bonifiée naturellement |
| Désert | Khorshemish, Luxur, Khemi, Harakht, Pteion | Vulnérable à la Peste de Stygie |
| Marécage | Set-Ptah | Terrain difficile, mobilité réduite |

### Valeur des provinces

| Type | PV de base | PV total |
|------|-----------|----------|
| Province normale | 1 | 1 |
| Province avec cité | 1 + 1 (cité) | 2 |
| Capitale (ex: Tarantia) | 2 + 1 (cité) | 3 |

### Adjacences (extrait)

Les provinces ne peuvent être attaquées militairement que si elles sont
**adjacentes** à une province déjà contrôlée par l'attaquant :

```
Tarantia ── Poitain ── Ianthe ── Ophiria ── Khorshemish ── Numalia
    │                    │           │
Gunderland            Anakia      Eldran ── Luxur ── Khemi
    │                                              │
  Tauran ── Belverus ── Phalander           Harakht ── Pteion
```

### Parcours de Conan (20 provinces ordonnées)

```
Tarantia → Gunderland → Tauran → Belverus → Phalander → Dinander →
Numalia → Khorshemish → Ophiria → Ianthe → Poitain → Bossonia →
Anakia → Harakht → Pteion → Luxur → Khemi → Set-Ptah → Eldran → Delmia
```

---

## 4. Les Dés

Chaque royaume dispose d'un **pool de 5 dés**, dont les faces varient selon le
royaume. À chaque tour d'action, le joueur (ou l'IA) lance tous ses dés et doit
allouer les résultats à différentes actions.

### Les 6 faces

| Face | Symbole | Action correspondante |
|------|---------|----------------------|
| **Épée** | Militaire (rouge) | Conquête de provinces |
| **Couronne** | Intrigue (or) | Jouer/piocher cartes intrigue |
| **Étoile** | Commerce (bleu clair) | Gain d'Or |
| **Crâne** | Sorcellerie (noir) | Jouer/piocher sorts |
| **Serpent** | Sorcellerie avancée (violet) | Sorts puissants (Stygie) |
| **Conan** | Alliance (orange) | Activer Conan dans sa province |

### Distribution par royaume

| Royaume | Épée | Couronne | Étoile | Crâne | Serpent | Conan |
|---------|------|----------|--------|-------|---------|-------|
| Aquilonie | 2 | 2 | 1 | 0 | 0 | 1 |
| Némédie | 1 | 3 | 1 | 0 | 0 | 1 |
| Ophir | 1 | 2 | 2 | 0 | 0 | 1 |
| Stygie | 1 | 1 | 0 | 2 | 1 | 1 |

---

## 5. Structure d'un tour (Année)

Un tour de jeu représente **une Année** et se divise en 4 phases séquentielles.
La partie dure **4 Années**.

```
┌─────────────────────────────────────────────────────────────┐
│                        UNE ANNÉE                            │
│                                                             │
│  [1] ÉVÉNEMENT  →  [2] CONAN  →  [3] ACTIONS  →  [4] SCORE │
│                                                             │
│  Tirage de       Déplacement    Chaque royaume   Décompte   │
│  carte événmt    automatique    joue une fois    des PV     │
└─────────────────────────────────────────────────────────────┘
```

---

### Phase 1 — Événement

Une **carte événement** est tirée du deck mélangé et son effet est immédiatement
résolu. Les événements peuvent :

- Déplacer Conan (avance de 1 à 3 provinces)
- Affecter tous les royaumes (perte de troupes, gain d'Or)
- Affecter un royaume spécifique (Stygie lors de l'Éclipse de Set)
- Modifier les règles du tour courant (tempête, sandstorm)

**Exemples de cartes tirées :**

| Carte | Effet |
|-------|-------|
| Le Guerrier Errant | Conan avance de 2, le royaume de la province ciblée gagne 1 PV |
| Raids des Pictistes | Toutes les provinces forestières perdent 1 troupe |
| Fête Royale | Chaque royaume avec une cité gagne 1 Or |
| Éclipse de Set | Stygie joue un sort gratuitement ce tour |
| Conan le Roi | Conan avance de 3, le royaume d'accueil marque 3 PV |

---

### Phase 2 — Mouvement de Conan

Si la carte événement a déclenché un mouvement de Conan, celui-ci avance du
nombre de cases indiqué sur son **parcours prédéfini** (circulaire sur les
20 provinces). Le token Conan est déplacé et les effets de présence s'appliquent.

---

### Phase 3 — Actions des Royaumes

Les royaumes jouent à tour de rôle dans un **ordre déterminé aléatoirement** en
début de partie. Chaque royaume joue **une fois** par Année.

**Séquence d'un tour de royaume :**

```
1. Lancer les 5 dés
2. Lire l'allocation (quelles faces sont tombées)
3. Choisir et exécuter UNE action principale par type de dé obtenu
   (Épée → Militaire, Couronne → Intrigue, etc.)
4. Passer au royaume suivant
```

> Le joueur humain choisit interactivement ses actions via les boutons de
> l'interface. L'IA décide automatiquement selon ses heuristiques.

---

### Phase 4 — Décompte de fin d'année

À la fin de chaque Année, les PV sont calculés et ajoutés aux totaux :

| Source | PV accordés |
|--------|-------------|
| Chaque province contrôlée | PV de la province (1 ou 2) |
| Cité dans une province contrôlée | +1 PV supplémentaire |
| Richesse (Or) | +1 PV par tranche de 3 Or |
| Cartes en main | +1 PV par tranche de 2 cartes |

Après le décompte de la **4e Année**, la partie se termine et le joueur avec
le plus de PV est déclaré vainqueur.

---

## 6. Les Actions en détail

### Action Militaire (Épée)

```
Attaquant : Épées lancées + bonus royaume (Aquilonie en plaine : +1)
Défenseur : Troupes ennemies présentes + 1 dé de défense (1d6 ≥ 4 → +1)

Si Attaque > Défense totale :
  → L'attaquant perd des troupes proportionnellement aux défenseurs
  → L'attaquant déploie 1 troupe dans la province conquise
  → La province change de contrôleur
  → L'attaquant gagne 1 PV immédiatement

Si Attaque ≤ Défense totale :
  → L'attaque échoue, aucune troupe perdue côté attaquant
```

**Contrainte de portée :** une province ne peut être attaquée que si elle est
adjacente à une province déjà contrôlée par l'attaquant. Exception : si le
royaume ne contrôle aucune province, il peut attaquer n'importe où.

---

### Action d'Intrigue (Couronne)

Deux effets possibles selon les cartes disponibles :

1. **Jouer une carte intrigue** de sa main (effet immédiat)
2. **Piocher une nouvelle carte intrigue** si la main est vide

**Cartes intrigue disponibles (8 types) :**

| Carte | Effet |
|-------|-------|
| Complot Royal | +2 PV immédiats |
| Alliance Secrète | Déplacer 2 troupes alliées entre provinces |
| Trésor Caché | +3 Or |
| Sabotage | Retirer 1 troupe d'une province ennemie aléatoire |
| Mercenaires | Déployer 2 troupes dans une province contrôlée |
| Assassinat | Neutraliser un héros adverse |
| Diplomatie | Prendre une province adjacente libre sans combat (+1 PV) |
| Espion Double | Forcer un adversaire à défausser 1 carte intrigue |

---

### Action de Commerce (Étoile)

Chaque Étoile rapporte de l'Or :

- **Standard :** 1 Or par Étoile
- **Ophir (capacité spéciale) :** 2 Or par Étoile

L'Or est utilisé dans le décompte de fin d'année (1 PV par 3 Or).

---

### Action de Sorcellerie (Crâne / Serpent)

Comme l'Intrigue, deux effets possibles :

1. **Lancer un sort** (carte sorcellerie en main)
2. **Apprendre un nouveau sort** (pioche dans le deck sorcellerie)

**Sorts disponibles (6 types) :**

| Sort | Effet |
|------|-------|
| Malédiction des Dieux | Force l'ennemi à relancer 2 de ses dés |
| Sacrifice à Set | +1 PV par troupe sacrifiée |
| Vision des Ténèbres | Révèle la prochaine carte événement |
| Invocation d'Ombre | Invoque une troupe invincible (+1 PV) |
| Fléau de Stygie | Détruit 1 troupe stygiène par province désertique |
| Tempête de Sable | Bloque tous les mouvements militaires ce tour |

> **Note :** La Stygie dispose d'une distribution de dés fortement orientée
> sorcellerie (Crânes + Serpents), la rendant de loin le royaume le plus puissant
> magiquement.

---

### Activation de Conan (face Conan)

L'activation de Conan fonctionne sur un système d'**alliance cumulatif** :

```
1ère activation, 3ème, 5ème... (impair) :
  → Déployer 1 troupe gratuite dans la province où se trouve Conan

2ème activation, 4ème, 6ème... (pair) :
  → Alliance renforcée : +2 PV immédiats
```

Le compteur `conan_alliance` par royaume permet de suivre les activations.

---

## 7. Conan

Conan est un **personnage neutre** qui se déplace sur son propre parcours
indépendamment de tout joueur. Il peut être activé par tout royaume avec la
face Conan sur ses dés.

### Règles de mouvement

- Conan avance **toujours vers l'avant** sur son parcours circulaire
- Il ne recule jamais
- Quand il atteint la fin du parcours (province 20 = Delmia), il revient
  en début (Tarantia) au prochain mouvement

### Effets de présence

La province où se trouve Conan est marquée d'un **token orange** sur le plateau.
Certaines cartes événements accordent des bonus au royaume contrôlant cette
province.

---

## 8. Les Cartes

### Deck Événements (12 cartes, réutilisées)

Le deck est mélangé en début de partie. Quand il est épuisé, le deck de défausse
est remélangé et réutilisé. Cela assure une certaine variété sans garantir l'ordre.

### Deck Intrigue (8 types × 2 exemplaires = 16 cartes)

Distribué au départ : chaque royaume reçoit **2 cartes intrigue** au setup.
Les cartes jouées sont défaussées définitivement.

### Deck Sorcellerie (6 types × 2 exemplaires = 12 cartes)

Accessible uniquement via les Crânes/Serpents. Aucune carte n'est distribuée
au départ — elles doivent être "apprises" pendant la partie.

---

## 9. Conditions de victoire

Fin de partie : après le décompte de la **4e Année**.

Le joueur avec le **plus grand total de PV** gagne. En cas d'égalité :

1. Le joueur avec le plus d'Or
2. Le joueur contrôlant le plus de provinces
3. Le joueur avec le plus de cartes en main

---

## 10. Intelligence Artificielle

L'IA suit une approche **heuristique à priorités** (aucun arbre de recherche,
aucun apprentissage automatique) — simple, prévisible, mais compétitive.

### Niveaux de difficulté

| Niveau | Comportement |
|--------|-------------|
| `easy` | 30% de chance d'une décision sous-optimale, actions réduites |
| `normal` | Choisit parmi les 3 meilleures cibles militaires aléatoirement |
| `hard` | Choisit toujours la cible optimale, aucune randomisation |

### Algorithme de sélection de cible militaire

```python
score(province) = total_vp × 2.0
               - défenseurs × 0.5
               + (1.0 si cité ennemie)

# Filtrage préalable : seules les provinces adjacentes aux provinces
# contrôlées sont candidates
# hard → top 1, normal → top 3 au hasard, easy → top 3 - 1 action omise
```

### Priorités des cartes intrigue (IA)

```
vp+2       → priorité 10  (gain direct de PV)
remove_enemy → priorité 8   (affaiblissement adverse)
diplomacy  → priorité 7   (expansion sans risque)
place_troops → priorité 6   (consolidation)
autres     → priorité 1
```

---

## 11. Architecture du code

```
Age of Conan/
├── main.py                       ← Point d'entrée, écran de sélection
├── requirements.txt              ← pygame>=2.5.0
└── age_of_conan/
    ├── game/
    │   ├── __init__.py
    │   ├── board.py              ← Modèle du plateau
    │   ├── dice.py               ← Modèle des dés
    │   ├── player.py             ← Modèle des royaumes et cartes
    │   ├── events.py             ← Deck d'événements
    │   ├── ai.py                 ← IA heuristique
    │   └── game.py               ← Moteur de jeu (GameState)
    └── ui/
        ├── __init__.py
        └── renderer.py           ← Interface Pygame
```

### Séparation des responsabilités

```
┌─────────────────────────────────────────────────────────┐
│                        main.py                          │
│   Sélection royaume → instancie GameState → lance UI    │
└──────────────────────────┬──────────────────────────────┘
                           │
           ┌───────────────┴──────────────┐
           │                              │
   ┌───────▼────────┐            ┌────────▼───────┐
   │   game/        │            │   ui/          │
   │   GameState    │◄───────────│   Renderer     │
   │   (moteur pur) │  lit/écrit │   (Pygame)     │
   └───┬────────────┘            └────────────────┘
       │
   ┌───┼──────────────────────────────────────┐
   │   │                                      │
   ▼   ▼   ▼   ▼   ▼                          │
board  dice  player  events  ai               │
                                              │
  Données pures, sans dépendance sur UI ──────┘
```

La couche `game/` ne dépend jamais de `ui/` — elle est **testable sans écran**.

---

### Description des modules

#### `board.py`

Contient uniquement des **données statiques** et des types :

- `Province` — dataclass avec nom, région, terrain, contrôleur, troupes, PV
- `PROVINCES` — liste des 20 provinces prédéfinies
- `PROVINCE_POSITIONS` — mapping `{nom: (col, row)}` pour le rendu
- `ADJACENCY` — graphe d'adjacence `{nom: [voisins]}`
- `CONAN_TRAIL` — liste ordonnée des 20 provinces du parcours de Conan
- `build_province_map()` — construit le dict `{nom: Province}` en début de partie

#### `dice.py`

- `DieFace` — enum des 6 faces
- `KINGDOM_DIE_FACES` — distribution des faces par royaume
- `DicePool` — lance les dés avec la distribution du royaume
- `DiceAllocation` — résultat aggregé d'un lancer (compte par face)

#### `player.py`

- `KingdomColor` — enum des couleurs RGB
- `IntrigueCard` / `SorceryCard` — dataclasses des cartes
- `INTRIGUE_DECK` / `SORCERY_DECK` — définitions des cartes
- `Kingdom` — état complet d'un royaume (PV, or, troupes, cartes, dés)
- `create_kingdoms()` — factory qui instancie les royaumes selon les paramètres

#### `events.py`

- `EventType` — catégories d'événements
- `EventCard` — dataclass d'une carte événement
- `EVENT_DECK` — les 12 cartes événements
- `EventDeck` — gestion du deck avec remélange automatique

#### `ai.py`

- `AIPlayer` — encapsule toute la logique de décision IA
- `decide_actions()` — retourne la liste d'actions à jouer selon l'allocation
- `_best_military_target()` — scoring des provinces candidates
- `choose_intrigue_card()` — sélection de carte par priorité
- `choose_province_for_deployment()` — placement défensif des troupes

#### `game.py`

Cœur du moteur — contient `GameState` avec :

| Méthode | Rôle |
|---------|------|
| `setup()` | Initialise plateau, royaumes, cartes, déploiement initial |
| `advance_phase()` | Fait progresser la machine à états |
| `roll_for_current_kingdom()` | Lance les dés du royaume actif |
| `execute_human_action()` | Résout l'action choisie par le joueur |
| `execute_ai_turn()` | Exécute le tour complet de l'IA |
| `_resolve_military()` | Combat avec calcul attaque/défense |
| `_resolve_intrigue()` | Résolution des effets de cartes intrigue |
| `_resolve_trade()` | Calcul du gain d'or |
| `_resolve_sorcery()` | Résolution des sorts |
| `_resolve_conan_activation()` | Alliance Conan cumulatif |
| `_resolve_event_phase()` | Application de l'événement tiré |
| `_resolve_scoring()` | Calcul des PV de fin d'année |

**Machine à états des phases :**

```
SETUP → EVENT → CONAN → ACTION (×n royaumes) → SCORING → EVENT (an+1)
                                                              │
                                                         après année 4
                                                              ▼
                                                            END
```

#### `renderer.py`

- `Button` — widget bouton avec hover et callback
- `Renderer` — gère tout le cycle Pygame :
  - `init()` — création fenêtre + polices
  - `run()` — boucle principale (event → update → draw)
  - `_draw_board()` — rendu des 20 provinces avec couleurs terrain/royaume
  - `_draw_log_panel()` — journal et dés en cours
  - `_draw_ui_bar()` — barre d'actions contextuelle
  - `_draw_kingdom_panel()` — statut des royaumes
  - `_draw_end_screen()` — classement final avec overlay

---

## 12. Flux d'exécution

### Démarrage

```
main.py
  └── kingdom_select_screen()        ← Fenêtre Pygame de sélection
        └── retourne "aquilonia"
  └── GameState(human_kingdom_id="aquilonia")
        └── setup()                  ← Initialisation complète
  └── Renderer(game).run()           ← Boucle de jeu
```

### Tour humain (Phase ACTION)

```
Renderer._build_buttons()
  └── Affiche "Lancer les dés"

[Clic joueur] → Renderer._roll_dice()
  └── GameState.roll_for_current_kingdom()
        └── Kingdom.roll_dice()
              └── DicePool.roll()    ← random.choice() × 5
        └── DiceAllocation.from_roll()

Renderer._build_buttons()
  └── Affiche boutons selon dés (Militaire, Intrigue, etc.)

[Clic joueur sur province] → selected_province = "Tarantia"

[Clic "Attaque Militaire"] → Renderer._action_military()
  └── GameState.execute_human_action(MILITARY, province="Tarantia")
        └── _resolve_military(kingdom, swords=2, "Tarantia")
              └── Calcul combat, modification Province, +1 PV
  └── GameState.advance_phase()      ← Passe au royaume suivant
  └── Renderer._run_ai_turns()       ← IA joue automatiquement
```

### Tour IA (Phase ACTION)

```
Renderer._run_ai_turns()
  while not is_human_turn():
    kid = turn_order[current_kingdom_idx]
    GameState.execute_ai_turn(kid)
      └── Kingdom.roll_dice()
      └── AIPlayer.decide_actions(game)
            └── _best_military_target()    ← scoring des provinces
      └── _resolve_military() / _resolve_intrigue() / ...
    GameState.advance_phase()
```

---

## 13. Guide d'extension

### Ajouter un nouveau royaume

1. Dans `board.py` — ajouter des provinces si nécessaire
2. Dans `dice.py` — ajouter une entrée dans `KINGDOM_DIE_FACES`
3. Dans `player.py` — ajouter dans `KINGDOM_NAMES`, `KINGDOM_COLORS_RGB`,
   `KINGDOM_ABILITIES` et le `home_map` dans `create_kingdoms()`
4. Dans `main.py` — ajouter dans la liste `KINGDOMS` de l'écran de sélection

### Ajouter une carte intrigue

Dans `player.py`, ajouter à `INTRIGUE_DECK` :

```python
IntrigueCard("Nom de la carte", "Description affichée", "effect_id"),
```

Puis dans `game.py`, dans `_resolve_intrigue()`, ajouter le bloc `elif effect == "effect_id"`.

### Ajouter un sort

Même principe dans `SORCERY_DECK` (player.py) puis `_resolve_sorcery()` (game.py).

### Ajouter une carte événement

Dans `events.py`, ajouter à `EVENT_DECK` :

```python
EventCard("Titre", EventType.MILITARY, "Description", "effect_id", conan_steps=0),
```

Puis dans `game.py`, dans `_apply_event()`, ajouter le bloc `elif eid == "effect_id"`.

### Ajouter un mode multijoueur (2–4 joueurs humains)

1. Dans `GameState`, modifier `num_ai` et `create_kingdoms()` pour accepter
   plusieurs `human_kingdom_id`
2. Dans `Renderer`, détecter le royaume humain courant et n'afficher les boutons
   interactifs que pour lui (les autres attendent)
3. Option réseau : encapsuler `execute_human_action()` dans un handler socket/websocket

### Ajouter un système de sauvegarde

`GameState` est entièrement composé de types Python standard — il suffit de le
sérialiser avec `pickle` ou `json` (après avoir rendu les enums sérialisables) :

```python
import pickle
# Sauvegarde
with open("save.pkl", "wb") as f:
    pickle.dump(game, f)
# Chargement
with open("save.pkl", "rb") as f:
    game = pickle.load(f)
```

---

*Ce document décrit l'état de la simulation à sa version initiale.
Toute modification du code doit mettre à jour les sections correspondantes.*
