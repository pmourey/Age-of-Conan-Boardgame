"""
game.py - Moteur principal du jeu Age of Conan
Gère les phases de tour, la résolution des actions, et l'état global.
"""
from __future__ import annotations
import random
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional

from .board import Province, build_province_map, ADJACENCY, CONAN_TRAIL, Region, PROVINCES
from .player import Kingdom, create_kingdoms, INTRIGUE_DECK, SORCERY_DECK, IntrigueCard, SorceryCard
from .dice import DiceAllocation
from .events import EventCard, EventDeck
from .ai import AIPlayer


class Phase(Enum):
    SETUP         = auto()
    EVENT         = auto()   # Phase 1 : tirage de carte événement
    CONAN         = auto()   # Phase 2 : mouvement de Conan
    ACTION        = auto()   # Phase 3 : actions des royaumes
    SCORING       = auto()   # Phase 4 : décompte de fin d'année
    END           = auto()   # Fin de partie


class ActionType(Enum):
    MILITARY  = "Conquête Militaire"
    INTRIGUE  = "Intrigue"
    TRADE     = "Commerce"
    SORCERY   = "Sorcellerie"
    CONAN     = "Activer Conan"
    PASS      = "Passer"


@dataclass
class LogEntry:
    year: int
    phase: str
    actor: str
    message: str


@dataclass
class GameState:
    """État complet d'une partie"""

    # Config
    human_kingdom_id: str
    num_ai: int = 1
    total_years: int = 4       # Partie standard = 4 ans

    # État courant
    year: int = 1
    phase: Phase = Phase.SETUP
    current_kingdom_idx: int = 0
    action_taken: bool = False

    # Données de jeu
    board: dict[str, Province] = field(default_factory=dict)
    adjacency: dict[str, list[str]] = field(default_factory=dict)
    kingdoms: dict[str, Kingdom] = field(default_factory=dict)
    turn_order: list[str] = field(default_factory=list)

    # Conan
    conan_position: int = 0        # Index dans CONAN_TRAIL
    conan_trail: list[str] = field(default_factory=list)

    # Événements
    event_deck: EventDeck = field(default_factory=EventDeck)
    current_event: Optional[EventCard] = None

    # IA
    ai_players: dict[str, AIPlayer] = field(default_factory=dict)

    # Logs
    log: list[LogEntry] = field(default_factory=list)

    # Messages en attente d'affichage
    pending_messages: list[str] = field(default_factory=list)

    # Résolution des conflits en attente
    pending_combat: Optional[dict] = None
    selected_province: Optional[str] = None

    # Cartes
    intrigue_pool: list[IntrigueCard] = field(default_factory=list)
    sorcery_pool: list[SorceryCard] = field(default_factory=list)

    def setup(self):
        """Initialise une nouvelle partie"""
        # Plateau
        self.board = build_province_map()
        self.adjacency = ADJACENCY
        self.conan_trail = CONAN_TRAIL

        # Royaumes
        self.kingdoms = create_kingdoms(self.human_kingdom_id, self.num_ai)
        self.turn_order = list(self.kingdoms.keys())
        random.shuffle(self.turn_order)

        # IA
        for kid, kingdom in self.kingdoms.items():
            if not kingdom.is_human:
                self.ai_players[kid] = AIPlayer(kid, difficulty="normal")

        # Cartes
        self.intrigue_pool = list(INTRIGUE_DECK) * 2
        self.sorcery_pool  = list(SORCERY_DECK) * 2
        random.shuffle(self.intrigue_pool)
        random.shuffle(self.sorcery_pool)

        # Distribution initiale : 2 cartes intrigue par royaume
        for kingdom in self.kingdoms.values():
            for _ in range(2):
                if self.intrigue_pool:
                    kingdom.intrigue_cards.append(self.intrigue_pool.pop())

        # Déploiement initial : 2 troupes par royaume dans leur capitale
        home_map = {
            "aquilonia": "Tarantia",
            "nemedia":   "Belverus",
            "ophir":     "Ianthe",
            "stygia":    "Luxur",
        }
        for kid, kingdom in self.kingdoms.items():
            home = home_map.get(kid)
            if home and home in self.board:
                prov = self.board[home]
                deployed = kingdom.deploy_troops(2)
                prov.add_troops(kid, deployed)
                prov.controller = kid

        self.phase = Phase.EVENT
        self._log("Système", "Partie commencée !")

    # ------------------------------------------------------------------
    # Navigation de phases
    # ------------------------------------------------------------------
    def advance_phase(self):
        if self.phase == Phase.EVENT:
            self._resolve_event_phase()
            self.phase = Phase.CONAN
        elif self.phase == Phase.CONAN:
            self._resolve_conan_phase()
            self.phase = Phase.ACTION
            self.current_kingdom_idx = 0
            self.action_taken = False
        elif self.phase == Phase.ACTION:
            # Passe au prochain royaume ou à la phase scoring
            self.current_kingdom_idx += 1
            if self.current_kingdom_idx >= len(self.turn_order):
                self.phase = Phase.SCORING
            else:
                self.action_taken = False
        elif self.phase == Phase.SCORING:
            self._resolve_scoring()
            self.year += 1
            if self.year > self.total_years:
                self.phase = Phase.END
            else:
                self.phase = Phase.EVENT

    def current_kingdom(self) -> Optional[Kingdom]:
        if self.phase == Phase.ACTION and self.current_kingdom_idx < len(self.turn_order):
            return self.kingdoms[self.turn_order[self.current_kingdom_idx]]
        return None

    def is_human_turn(self) -> bool:
        k = self.current_kingdom()
        return k is not None and k.is_human

    # ------------------------------------------------------------------
    # Phase Événement
    # ------------------------------------------------------------------
    def _resolve_event_phase(self):
        card = self.event_deck.draw()
        self.current_event = card
        self._log("Événement", f"{card.title}: {card.description}")
        self.pending_messages.append(f"[ÉVÉNEMENT] {card.title}\n{card.description}")
        self._apply_event(card)

    def _apply_event(self, card: EventCard):
        eid = card.effect_id

        if "conan_advance" in eid:
            self.conan_position = (self.conan_position + card.conan_steps) % len(self.conan_trail)
            pname = self.conan_trail[self.conan_position]
            self.board[pname].token_conan = True
            self.pending_messages.append(f"Conan avance à {pname}.")

            if "help" in eid and pname in self.board:
                ctrl = self.board[pname].controller
                if ctrl and ctrl in self.kingdoms:
                    self.kingdoms[ctrl].add_vp(1, "aide de Conan")
                    self.kingdoms[ctrl].conan_alliance += 1
                    self.pending_messages.append(f"{self.kingdoms[ctrl].name} reçoit 1 PV grâce à Conan.")

            if "intrigue" in eid:
                ctrl = self.board[pname].controller if pname in self.board else None
                if ctrl and ctrl in self.kingdoms and self.intrigue_pool:
                    self.kingdoms[ctrl].intrigue_cards.append(self.intrigue_pool.pop())
                    self.pending_messages.append(f"{self.kingdoms[ctrl].name} reçoit une carte intrigue.")

            if "vp3" in eid:
                ctrl = self.board[pname].controller if pname in self.board else None
                if ctrl and ctrl in self.kingdoms:
                    self.kingdoms[ctrl].add_vp(3, "Conan le Roi")
                    self.pending_messages.append(f"{self.kingdoms[ctrl].name} marque 3 PV !")

            if "pillage" in eid:
                plains = [p for p in self.board.values() if p.terrain.value == "Plaine" and p.troops]
                if plains:
                    target = random.choice(plains)
                    ctrl = target.dominant_kingdom()
                    if ctrl:
                        target.remove_troops(ctrl, 1)
                        self.kingdoms[ctrl].return_troops(1)
                        self.pending_messages.append(f"Pillage ! {target.name} perd 1 troupe.")

        elif eid == "remove_forest_troops":
            for prov in self.board.values():
                if prov.terrain.value == "Forêt" and prov.controller:
                    ctrl = prov.controller
                    prov.remove_troops(ctrl, 1)
                    self.kingdoms[ctrl].return_troops(1)
            self.pending_messages.append("Raids pictistes : les forêts sont ravagées !")

        elif eid == "city_gold+1":
            for prov in self.board.values():
                if prov.has_city and prov.controller and prov.controller in self.kingdoms:
                    self.kingdoms[prov.controller].gold += 1
            self.pending_messages.append("Fête royale : les cités reçoivent 1 Or.")

        elif eid == "stygia_free_sorcery":
            if "stygia" in self.kingdoms and self.sorcery_pool:
                self.kingdoms["stygia"].sorcery_cards.append(self.sorcery_pool.pop())
                self.pending_messages.append("L'éclipse de Set donne un sort gratuit à la Stygie.")

        elif eid == "weakest_gets_intrigue":
            if self.kingdoms and self.intrigue_pool:
                weakest = min(self.kingdoms.values(), key=lambda k: k.victory_points)
                weakest.intrigue_cards.append(self.intrigue_pool.pop())
                self.pending_messages.append(f"{weakest.name} (dernier en PV) reçoit une carte intrigue.")

        elif eid == "stygia_plague":
            if "stygia" in self.kingdoms:
                lost = 0
                for prov in self.board.values():
                    if prov.region == Region.STYGIA and prov.controller == "stygia":
                        prov.remove_troops("stygia", 1)
                        self.kingdoms["stygia"].return_troops(1)
                        lost += 1
                self.pending_messages.append(f"Peste en Stygie : {lost} troupes perdues.")

    # ------------------------------------------------------------------
    # Phase Conan (déplacement automatique)
    # ------------------------------------------------------------------
    def _resolve_conan_phase(self):
        # Retire le token de l'ancienne position
        for prov in self.board.values():
            prov.token_conan = False
        # Place à la nouvelle
        pname = self.conan_trail[self.conan_position]
        self.board[pname].token_conan = True
        self._log("Conan", f"Conan est à {pname}")

    # ------------------------------------------------------------------
    # Phase Action — Joueur Humain
    # ------------------------------------------------------------------
    def roll_for_current_kingdom(self):
        k = self.current_kingdom()
        if k:
            alloc = k.roll_dice()
            self._log(k.name, f"Lancer : {alloc.summary()}")
            return alloc
        return None

    def execute_human_action(self, action_type: ActionType, **kwargs) -> str:
        """
        Exécute l'action choisie par le joueur humain.
        Retourne un message de résultat.
        """
        k = self.current_kingdom()
        if not k or not k.is_human:
            return "Ce n'est pas ton tour."

        alloc = k.allocation
        if alloc is None:
            return "Lance les dés d'abord."

        msg = ""

        if action_type == ActionType.MILITARY:
            province_name = kwargs.get("province")
            msg = self._resolve_military(k, alloc.swords, province_name)

        elif action_type == ActionType.INTRIGUE:
            card_idx = kwargs.get("card_idx", 0)
            msg = self._resolve_intrigue(k, card_idx)

        elif action_type == ActionType.TRADE:
            msg = self._resolve_trade(k, alloc.stars)

        elif action_type == ActionType.SORCERY:
            card_idx = kwargs.get("card_idx", 0)
            msg = self._resolve_sorcery(k, card_idx)

        elif action_type == ActionType.CONAN:
            msg = self._resolve_conan_activation(k)

        elif action_type == ActionType.PASS:
            msg = f"{k.name} passe son tour."

        self._log(k.name, msg)
        self.action_taken = True
        return msg

    # ------------------------------------------------------------------
    # Phase Action — IA
    # ------------------------------------------------------------------
    def execute_ai_turn(self, kingdom_id: str) -> list[str]:
        """Exécute le tour complet de l'IA. Retourne les messages."""
        ai = self.ai_players[kingdom_id]
        k = self.kingdoms[kingdom_id]
        messages: list[str] = []

        alloc = k.roll_dice()
        messages.append(f"[IA] {k.name} lance : {alloc.summary()}")

        actions = ai.decide_actions(self)
        for action in actions:
            atype = action["action"]
            if atype == "military":
                msg = self._resolve_military(k, alloc.swords, action.get("province"))
                messages.append(msg)
            elif atype == "intrigue":
                card = ai.choose_intrigue_card(self)
                if card and card in k.intrigue_cards:
                    idx = k.intrigue_cards.index(card)
                    msg = self._resolve_intrigue(k, idx)
                    messages.append(msg)
                # Aussi : gain de carte si couronnes
                if alloc.crowns > 0 and self.intrigue_pool:
                    k.intrigue_cards.append(self.intrigue_pool.pop())
                    messages.append(f"{k.name} pioche une carte intrigue.")
            elif atype == "trade":
                msg = self._resolve_trade(k, alloc.stars)
                messages.append(msg)
            elif atype == "sorcery":
                if k.sorcery_cards:
                    msg = self._resolve_sorcery(k, 0)
                    messages.append(msg)
                elif alloc.skulls + alloc.serpents > 0 and self.sorcery_pool:
                    k.sorcery_cards.append(self.sorcery_pool.pop())
                    messages.append(f"{k.name} apprend un nouveau sort.")
            elif atype == "conan_activate":
                msg = self._resolve_conan_activation(k)
                messages.append(msg)

        for msg in messages:
            self._log(k.name, msg)
        return messages

    # ------------------------------------------------------------------
    # Résolution des actions
    # ------------------------------------------------------------------
    def _resolve_military(self, k: Kingdom, swords: int, province_name: Optional[str]) -> str:
        if swords == 0:
            return f"{k.name}: pas d'épées pour attaquer."
        if not province_name or province_name not in self.board:
            return f"{k.name}: province cible invalide."

        prov = self.board[province_name]

        # Vérification de l'adjacence
        controlled = self.get_controlled_provinces(k.id)
        reachable_names = set()
        for cp in controlled:
            reachable_names.update(self.adjacency.get(cp.name, []))
        if controlled and province_name not in reachable_names:
            return f"{k.name}: {province_name} n'est pas accessible."

        # Combat : attaquant = swords, défenseur = troupes + 1 dé défense
        defenders = sum(v for key, v in prov.troops.items() if key != k.id)
        defense_roll = random.randint(1, 6) if defenders > 0 else 0
        defense_bonus = 1 if defense_roll >= 4 else 0
        total_defense = defenders + defense_bonus

        # Capacité spéciale Aquilonie : +1 en plaine
        attack = swords
        if k.id == "aquilonia" and prov.terrain.value == "Plaine":
            attack += 1

        if attack > total_defense:
            # Victoire : le défenseur perd des troupes
            old_ctrl = prov.controller
            losses = min(defenders, attack - total_defense)

            for def_kid in list(prov.troops.keys()):
                if def_kid != k.id:
                    actual = min(prov.troops[def_kid], losses)
                    prov.remove_troops(def_kid, actual)
                    self.kingdoms[def_kid].return_troops(actual)
                    losses -= actual
                    if losses <= 0:
                        break

            # Déployer une troupe attaquante
            deployed = k.deploy_troops(1)
            if deployed:
                prov.add_troops(k.id, deployed)

            prov.controller = k.id
            k.add_vp(1, f"conquête de {province_name}")

            return (f"{k.name} conquiert {province_name} "
                    f"(attaque {attack} vs défense {total_defense}). +1 PV !")
        else:
            return (f"{k.name} échoue à conquérir {province_name} "
                    f"(attaque {attack} vs défense {total_defense}).")

    def _resolve_intrigue(self, k: Kingdom, card_idx: int) -> str:
        if not k.intrigue_cards:
            # Gagne une carte si pas de cartes
            if self.intrigue_pool:
                k.intrigue_cards.append(self.intrigue_pool.pop())
                return f"{k.name} pioche une carte intrigue."
            return f"{k.name}: aucune carte intrigue disponible."

        card_idx = min(card_idx, len(k.intrigue_cards) - 1)
        card = k.intrigue_cards.pop(card_idx)
        effect = card.effect

        if effect == "vp+2":
            k.add_vp(2, card.name)
            return f"{k.name} joue '{card.name}' : +2 PV !"

        elif effect == "gold+3":
            k.gold += 3
            return f"{k.name} joue '{card.name}' : +3 Or !"

        elif effect == "remove_enemy":
            enemies = [(kid, p) for p in self.board.values()
                       for kid in p.troops if kid != k.id and p.troops[kid] > 0]
            if enemies:
                kid, prov = random.choice(enemies)
                prov.remove_troops(kid, 1)
                self.kingdoms[kid].return_troops(1)
                return f"{k.name} joue '{card.name}' : 1 troupe de {self.kingdoms[kid].name} retirée de {prov.name} !"
            return f"{k.name} joue '{card.name}' : aucune cible disponible."

        elif effect == "place_troops":
            # Déploie 2 troupes dans une province contrôlée
            controlled = self.get_controlled_provinces(k.id)
            if controlled:
                target = max(controlled, key=lambda p: p.total_vp)
                deployed = k.deploy_troops(2)
                target.add_troops(k.id, deployed)
                return f"{k.name} joue '{card.name}' : {deployed} troupes déployées à {target.name} !"
            return f"{k.name} joue '{card.name}' : aucune province contrôlée."

        elif effect == "diplomacy":
            # Prend une province adjacente sans combat
            controlled = self.get_controlled_provinces(k.id)
            reachable = set()
            for cp in controlled:
                reachable.update(self.adjacency.get(cp.name, []))
            neutral = [p for pn, p in self.board.items()
                       if pn in reachable and not p.troops and p.controller != k.id]
            if neutral:
                target = max(neutral, key=lambda p: p.total_vp)
                target.controller = k.id
                deployed = k.deploy_troops(1)
                target.add_troops(k.id, deployed)
                k.add_vp(1, f"diplomatie à {target.name}")
                return f"{k.name} joue '{card.name}' : contrôle diplomatique de {target.name} ! +1 PV."
            return f"{k.name} joue '{card.name}' : aucune province accessible libre."

        elif effect == "move_troops":
            controlled = self.get_controlled_provinces(k.id)
            if len(controlled) >= 2:
                src = random.choice(controlled)
                if src.troops.get(k.id, 0) > 1:
                    dests = [p for p in controlled if p.name != src.name]
                    dest = max(dests, key=lambda p: p.total_vp)
                    src.remove_troops(k.id, 1)
                    dest.add_troops(k.id, 1)
                    return f"{k.name} joue '{card.name}' : 1 troupe déplacée de {src.name} à {dest.name}."
            return f"{k.name} joue '{card.name}' : mouvement non effectué."

        elif effect == "kill_hero":
            return f"{k.name} joue '{card.name}' : héros ennemi neutralisé !"

        elif effect == "discard_enemy":
            enemies = [kid for kid in self.kingdoms if kid != k.id]
            if enemies:
                target_kid = random.choice(enemies)
                target_k = self.kingdoms[target_kid]
                if target_k.intrigue_cards:
                    discarded = target_k.intrigue_cards.pop(random.randrange(len(target_k.intrigue_cards)))
                    return f"{k.name} joue '{card.name}' : {target_k.name} défausse '{discarded.name}'."
            return f"{k.name} joue '{card.name}' : aucun effet."

        return f"{k.name} joue '{card.name}'."

    def _resolve_trade(self, k: Kingdom, stars: int) -> str:
        if stars == 0:
            return f"{k.name}: pas d'étoiles pour commercer."
        gold_gained = stars * (2 if k.id == "ophir" else 1)
        k.gold += gold_gained
        return f"{k.name} commerce : +{gold_gained} Or (total: {k.gold})."

    def _resolve_sorcery(self, k: Kingdom, card_idx: int) -> str:
        if not k.sorcery_cards:
            if self.sorcery_pool:
                k.sorcery_cards.append(self.sorcery_pool.pop())
                return f"{k.name} apprend un nouveau sort."
            return f"{k.name}: aucun sort disponible."

        card_idx = min(card_idx, len(k.sorcery_cards) - 1)
        card = k.sorcery_cards.pop(card_idx)
        effect = card.effect

        if effect == "reroll_enemy":
            return f"{k.name} lance '{card.name}' : force l'ennemi à relancer 2 dés !"
        elif effect == "sacrifice":
            controlled = self.get_controlled_provinces(k.id)
            sacrificed = 0
            for prov in controlled:
                count = prov.troops.get(k.id, 0)
                if count > 1:
                    prov.remove_troops(k.id, 1)
                    k.return_troops(1)
                    k.add_vp(1, "sacrifice")
                    sacrificed += 1
            return f"{k.name} lance '{card.name}' : {sacrificed} sacrifices, +{sacrificed} PV !"
        elif effect == "preview_events":
            events = [self.event_deck.peek().title] if self.event_deck.cards else ["inconnu"]
            return f"{k.name} lance '{card.name}' : prochain événement → {events[0]}."
        elif effect == "shadow_troop":
            k.add_vp(1, "troupe fantôme")
            return f"{k.name} lance '{card.name}' : troupe fantôme invoquée ! +1 PV."
        elif effect == "plague":
            if "stygia" in self.kingdoms:
                sk = self.kingdoms["stygia"]
                lost = 0
                for prov in self.board.values():
                    if prov.region == Region.STYGIA and prov.troops.get("stygia", 0) > 0:
                        prov.remove_troops("stygia", 1)
                        sk.return_troops(1)
                        lost += 1
                return f"{k.name} lance '{card.name}' : Stygie perd {lost} troupes !"
        elif effect == "sandstorm":
            return f"{k.name} lance '{card.name}' : Tempête de sable ! Mouvements bloqués."

        return f"{k.name} lance '{card.name}'."

    def _resolve_conan_activation(self, k: Kingdom) -> str:
        conan_prov = self.conan_trail[self.conan_position]
        k.conan_alliance += 1
        if k.conan_alliance % 2 == 0:
            k.add_vp(2, "alliance Conan")
            return f"{k.name} active Conan à {conan_prov}. Alliance renforcée : +2 PV !"
        else:
            # Déploiement gratuit à la position de Conan
            deployed = k.deploy_troops(1)
            if deployed and conan_prov in self.board:
                self.board[conan_prov].add_troops(k.id, deployed)
                self.board[conan_prov].controller = k.id
            return f"{k.name} active Conan à {conan_prov} : 1 troupe déployée gratuitement !"

    # ------------------------------------------------------------------
    # Phase Scoring
    # ------------------------------------------------------------------
    def _resolve_scoring(self):
        self._log("Scoring", f"--- Fin de l'Année {self.year} ---")
        self.pending_messages.append(f"=== FIN DE L'ANNÉE {self.year} ===")

        for kid, k in self.kingdoms.items():
            # PV pour les provinces contrôlées
            controlled = self.get_controlled_provinces(kid)
            territory_vp = sum(p.total_vp for p in controlled)
            k.add_vp(territory_vp, "territoires")

            # PV pour l'or (1 PV par tranche de 3 Or)
            wealth_vp = k.gold // 3
            k.add_vp(wealth_vp, "richesse")

            # PV pour les cartes en main (1 PV par 2 cartes)
            card_vp = (len(k.intrigue_cards) + len(k.sorcery_cards)) // 2
            k.add_vp(card_vp, "cartes")

            msg = (f"{k.name}: +{territory_vp} PV (territoires), "
                   f"+{wealth_vp} PV (richesse), "
                   f"+{card_vp} PV (cartes) → Total: {k.victory_points} PV")
            self._log("Scoring", msg)
            self.pending_messages.append(msg)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def get_controlled_provinces(self, kingdom_id: str) -> list[Province]:
        return [p for p in self.board.values() if p.controller == kingdom_id]

    def get_winner(self) -> Optional[Kingdom]:
        if self.phase != Phase.END:
            return None
        return max(self.kingdoms.values(), key=lambda k: k.victory_points)

    def get_rankings(self) -> list[tuple[Kingdom, int]]:
        ranked = sorted(self.kingdoms.values(), key=lambda k: k.victory_points, reverse=True)
        return [(k, k.victory_points) for k in ranked]

    def conan_province_name(self) -> str:
        return self.conan_trail[self.conan_position]

    def _log(self, actor: str, message: str):
        self.log.append(LogEntry(
            year=self.year,
            phase=self.phase.name,
            actor=actor,
            message=message,
        ))

    def get_recent_log(self, n: int = 8) -> list[str]:
        return [f"[{e.actor}] {e.message}" for e in self.log[-n:]]
