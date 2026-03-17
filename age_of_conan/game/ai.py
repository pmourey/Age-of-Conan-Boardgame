"""
ai.py - Intelligence Artificielle pour l'adversaire computer.
Implémente une IA de niveau intermédiaire basée sur des heuristiques.
"""
from __future__ import annotations
import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .game import GameState

from .dice import DiceAllocation, DieFace
from .board import Province


class AIPlayer:
    """
    IA heuristique pour Age of Conan.
    Priorités:
      1. Conquérir les provinces à cité haute valeur
      2. Maintenir les provinces contrôlées
      3. Accumuler des PV via l'intrigue
      4. Utiliser Conan quand disponible
    """

    def __init__(self, kingdom_id: str, difficulty: str = "normal"):
        self.kingdom_id = kingdom_id
        self.difficulty = difficulty   # "easy" | "normal" | "hard"

    # ------------------------------------------------------------------
    # Choix de l'action principale selon l'allocation de dés
    # ------------------------------------------------------------------
    def decide_actions(self, game: "GameState") -> list[dict]:
        """
        Retourne une liste d'actions à jouer ce tour,
        sous forme de dicts {action, **params}.
        """
        kingdom = game.kingdoms[self.kingdom_id]
        alloc = kingdom.allocation
        if alloc is None:
            return []

        actions: list[dict] = []

        # --- Dés Épée : conquête militaire ---
        if alloc.swords > 0:
            target = self._best_military_target(game)
            if target:
                actions.append({
                    "action": "military",
                    "province": target.name,
                    "dice_used": alloc.swords,
                })

        # --- Dés Couronne : intrigue ---
        if alloc.crowns > 0:
            actions.append({
                "action": "intrigue",
                "dice_used": alloc.crowns,
            })

        # --- Dés Étoile : commerce ---
        if alloc.stars > 0:
            actions.append({
                "action": "trade",
                "dice_used": alloc.stars,
            })

        # --- Dés Crâne/Serpent : sorcellerie ---
        if alloc.skulls + alloc.serpents > 0:
            actions.append({
                "action": "sorcery",
                "dice_used": alloc.skulls + alloc.serpents,
            })

        # --- Conan ---
        if alloc.conan > 0:
            actions.append({"action": "conan_activate"})

        # Aléatoirité selon difficulté
        if self.difficulty == "easy" and random.random() < 0.3:
            random.shuffle(actions)
            actions = actions[:max(1, len(actions) - 1)]

        return actions

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _best_military_target(self, game: "GameState") -> Province | None:
        """Choisit la meilleure province à attaquer"""
        kingdom = game.kingdoms[self.kingdom_id]
        controlled = game.get_controlled_provinces(self.kingdom_id)

        candidates: list[tuple[float, Province]] = []
        for pname, prov in game.board.items():
            if prov.controller == self.kingdom_id:
                continue
            # Provinces adjacentes aux provinces contrôlées
            is_reachable = any(
                pname in game.adjacency.get(cp.name, [])
                for cp in controlled
            ) or not controlled  # Si aucune province, peuvent attaquer n'importe où

            if not is_reachable:
                continue

            score = prov.total_vp * 2.0
            # Bonus si peu de défenseurs
            defenders = sum(
                v for k, v in prov.troops.items() if k != self.kingdom_id
            )
            score -= defenders * 0.5
            # Pénalité si c'est la capitale d'un adversaire
            if prov.has_city and prov.controller:
                score += 1.0

            candidates.append((score, prov))

        if not candidates:
            # Attaquer n'importe quelle province non contrôlée
            uncontrolled = [p for p in game.board.values() if p.controller != self.kingdom_id]
            return random.choice(uncontrolled) if uncontrolled else None

        candidates.sort(key=lambda x: x[0], reverse=True)
        # Hard: toujours le meilleur / easy: parfois sous-optimal
        if self.difficulty == "hard":
            return candidates[0][1]
        else:
            top = candidates[:3]
            return random.choice(top)[1]

    def choose_intrigue_card(self, game: "GameState"):
        """Choisit quelle carte intrigue jouer"""
        kingdom = game.kingdoms[self.kingdom_id]
        if not kingdom.intrigue_cards:
            return None
        # Préfère les cartes qui donnent des PV ou tuent des troupes
        priority = {"vp+2": 10, "remove_enemy": 8, "place_troops": 6, "diplomacy": 7}
        best = max(
            kingdom.intrigue_cards,
            key=lambda c: priority.get(c.effect, 1),
        )
        return best

    def choose_province_for_deployment(self, game: "GameState", count: int) -> str | None:
        """Choisit où déployer des troupes supplémentaires"""
        controlled = game.get_controlled_provinces(self.kingdom_id)
        # Préfère renforcer les provinces avec cité ou à haute valeur
        if controlled:
            return max(controlled, key=lambda p: p.total_vp).name
        # Sinon, province home du royaume
        home_map = {
            "aquilonia": "Tarantia",
            "nemedia":   "Belverus",
            "ophir":     "Ianthe",
            "stygia":    "Luxur",
        }
        return home_map.get(self.kingdom_id)
