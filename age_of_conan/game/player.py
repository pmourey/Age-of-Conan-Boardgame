"""
player.py - Royaumes et joueurs pour Age of Conan
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from .dice import DicePool, DiceAllocation


class KingdomColor(Enum):
    AQUILONIA = (0xE8, 0xD4, 0x6A)   # Or/Jaune
    NEMEDIA   = (0x5B, 0xA3, 0xD5)   # Bleu
    OPHIR     = (100, 180, 80)        # Vert
    STYGIA    = (0xC0, 0x30, 0x30)   # Rouge foncé


# Capacités spéciales de chaque royaume
KINGDOM_ABILITIES: dict[str, str] = {
    "aquilonia": "Maîtrise Militaire: +1 Épée sur toute attaque en plaine",
    "nemedia":   "Réseau d'Espionnage: les Couronnes valent 2 actions d'intrigue",
    "ophir":     "Richesse Marchande: les Étoiles rapportent 2 Or",
    "stygia":    "Sorcellerie Ancienne: les Crânes/Serpents permettent des sorts puissants",
}

KINGDOM_COLORS_RGB: dict[str, tuple[int, int, int]] = {
    "aquilonia": (232, 212, 106),
    "nemedia":   (91,  163, 213),
    "ophir":     (100, 180,  80),
    "stygia":    (192,  48,  48),
    "computer":  (150, 100, 200),
}

KINGDOM_NAMES: dict[str, str] = {
    "aquilonia": "Aquilonie",
    "nemedia":   "Némédie",
    "ophir":     "Ophir",
    "stygia":    "Stygie",
}


@dataclass
class IntrigueCard:
    name: str
    description: str
    effect: str  # identifiant de l'effet à résoudre dans Game

@dataclass
class SorceryCard:
    name: str
    description: str
    effect: str


# Decks de cartes simplifiés
INTRIGUE_DECK: list[IntrigueCard] = [
    IntrigueCard("Complot Royal",      "Gagnez 2 PV immédiatement",          "vp+2"),
    IntrigueCard("Alliance Secrète",   "Déplacez 2 troupes alliées",         "move_troops"),
    IntrigueCard("Trésor Caché",       "Gagnez 3 Or",                        "gold+3"),
    IntrigueCard("Sabotage",           "Retirez 1 troupe d'un adversaire",   "remove_enemy"),
    IntrigueCard("Mercenaires",        "Placez 2 troupes dans toute province","place_troops"),
    IntrigueCard("Assassinat",         "Neutralisez un héros adverse",       "kill_hero"),
    IntrigueCard("Diplomatie",         "Prenez le contrôle d'une province adjacente sans combat","diplomacy"),
    IntrigueCard("Espion Double",      "Regardez la main adverse et défaussez 1 carte","discard_enemy"),
]

SORCERY_DECK: list[SorceryCard] = [
    SorceryCard("Malédiction des Dieux", "Lancez 2 dés ennemis à refaire",   "reroll_enemy"),
    SorceryCard("Sacrifice à Set",       "Gagnez 1 PV par troupe sacrifiée", "sacrifice"),
    SorceryCard("Vision des Ténèbres",   "Regardez les 3 prochains événements","preview_events"),
    SorceryCard("Invocation d'Ombre",    "Placez une troupe fantôme invincible pendant 1 tour","shadow_troop"),
    SorceryCard("Fléau de Stygie",       "Toutes les troupes numa en Stygie sont détruites","plague"),
    SorceryCard("Tempête de Sable",      "Aucun mouvement militaire possible ce tour","sandstorm"),
]


@dataclass
class Kingdom:
    id: str            # clé: "aquilonia", "nemedia", etc.
    name: str
    color: tuple[int, int, int]
    is_human: bool

    # Ressources
    victory_points: int = 0
    gold: int = 5
    troops_reserve: int = 12  # troupes disponibles (hors plateau)

    # Cartes en main
    intrigue_cards: list[IntrigueCard] = field(default_factory=list)
    sorcery_cards: list[SorceryCard]   = field(default_factory=list)

    # Dés
    dice_pool: DicePool = field(init=False)
    last_roll: list = field(default_factory=list)
    allocation: Optional[DiceAllocation] = None

    # Bonus de royaume
    conan_alliance: int = 0  # nombre de fois que Conan a aidé ce royaume

    def __post_init__(self):
        self.dice_pool = DicePool(kingdom_id=self.id)

    def roll_dice(self) -> DiceAllocation:
        self.last_roll = self.dice_pool.roll()
        self.allocation = DiceAllocation.from_roll(self.last_roll)
        return self.allocation

    def add_vp(self, amount: int, reason: str = ""):
        self.victory_points += amount

    def spend_gold(self, amount: int) -> bool:
        if self.gold >= amount:
            self.gold -= amount
            return True
        return False

    def deploy_troops(self, count: int) -> int:
        """Retourne le nombre de troupes effectivement déployables"""
        actual = min(count, self.troops_reserve)
        self.troops_reserve -= actual
        return actual

    def return_troops(self, count: int):
        self.troops_reserve += count


def create_kingdoms(human_kingdom_id: str, num_ai: int = 1) -> dict[str, Kingdom]:
    """Crée les royaumes pour une partie"""
    all_ids = ["aquilonia", "nemedia", "ophir", "stygia"]
    kingdoms: dict[str, Kingdom] = {}

    kingdoms[human_kingdom_id] = Kingdom(
        id=human_kingdom_id,
        name=KINGDOM_NAMES[human_kingdom_id],
        color=KINGDOM_COLORS_RGB[human_kingdom_id],
        is_human=True,
    )

    ai_ids = [k for k in all_ids if k != human_kingdom_id][:num_ai]
    for kid in ai_ids:
        kingdoms[kid] = Kingdom(
            id=kid,
            name=KINGDOM_NAMES[kid],
            color=KINGDOM_COLORS_RGB[kid],
            is_human=False,
        )

    return kingdoms
