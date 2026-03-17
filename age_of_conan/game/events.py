"""
events.py - Cartes événements et aventures de Conan
"""
import random
from dataclasses import dataclass
from enum import Enum


class EventType(Enum):
    CONAN_MOVES    = "Conan Avance"
    MILITARY       = "Événement Militaire"
    POLITICAL      = "Événement Politique"
    MAGICAL        = "Événement Magique"
    CONAN_QUEST    = "Quête de Conan"


@dataclass
class EventCard:
    title: str
    event_type: EventType
    description: str
    effect_id: str       # identifiant résolu dans Game
    conan_steps: int = 0 # nombre de cases Conan avance (si applicable)
    flavor: str = ""     # texte narratif


EVENT_DECK: list[EventCard] = [
    EventCard(
        "Le Guerrier Errant",
        EventType.CONAN_QUEST,
        "Conan avance de 2 provinces et aide le royaume local.",
        "conan_advance_2_help",
        conan_steps=2,
        flavor='"Je ne suis ni roi ni esclave." — Conan'
    ),
    EventCard(
        "Raids des Pictistes",
        EventType.MILITARY,
        "Toutes les provinces forestières perdent 1 troupe de leur contrôleur.",
        "remove_forest_troops",
        flavor="Les Pictistes descendent des collines."
    ),
    EventCard(
        "Fête Royale",
        EventType.POLITICAL,
        "Chaque royaume avec une cité gagne 1 Or.",
        "city_gold+1",
        flavor="Les festivités renforcent les liens commerciaux."
    ),
    EventCard(
        "Éclipse de Set",
        EventType.MAGICAL,
        "La Stygie peut jouer une carte sorcellerie gratuitement ce tour.",
        "stygia_free_sorcery",
        flavor="Le serpent-dieu tend sa main sur Hyboria."
    ),
    EventCard(
        "La Sorcière de Bruma",
        EventType.CONAN_QUEST,
        "Conan avance de 1 et gagne une carte intrigue pour le royaume allié.",
        "conan_advance_1_intrigue",
        conan_steps=1,
        flavor='"Ta destinée est grande, barbare." — Pelias'
    ),
    EventCard(
        "Invasion Hyrkanique",
        EventType.MILITARY,
        "Une province neutre du centre devient contestée : chaque joueur peut y envoyer 2 troupes.",
        "contested_province",
        flavor="Les cavaliers de l'est déferlent sur les plaines."
    ),
    EventCard(
        "Semailles de Discorde",
        EventType.POLITICAL,
        "Le joueur avec le moins de PV gagne 1 carte intrigue.",
        "weakest_gets_intrigue",
        flavor="La fortune sourit aux humbles."
    ),
    EventCard(
        "Conan le Roi",
        EventType.CONAN_QUEST,
        "Conan avance de 3. Le royaume où il s'arrête marque 3 PV.",
        "conan_advance_3_vp3",
        conan_steps=3,
        flavor='"Par Crom ! Je suis le roi de ce pays !" — Conan'
    ),
    EventCard(
        "Peste en Stygie",
        EventType.MAGICAL,
        "La Stygie perd 1 troupe par province désertique contrôlée.",
        "stygia_plague",
        flavor="Le dieu serpent exige son dû."
    ),
    EventCard(
        "Traité Commercial",
        EventType.POLITICAL,
        "Chaque joueur avec 3+ étoiles dans son allocation gagne 2 Or.",
        "trade_bonus",
        flavor="Les marchands d'Aquilonie tissent leurs réseaux."
    ),
    EventCard(
        "Le Sorcier Noir",
        EventType.MAGICAL,
        "Tous les Crânes ce tour comptent comme Serpents.",
        "skulls_as_serpents",
        flavor="Thoth-Amon agite les ombres d'Hyboria."
    ),
    EventCard(
        "Pillage Barbare",
        EventType.MILITARY,
        "Conan avance de 2. Une province en plaine perd 1 troupe.",
        "conan_advance_2_pillage",
        conan_steps=2,
        flavor="Les Cimmériens ne distinguent pas ami d'ennemi."
    ),
]


class EventDeck:
    def __init__(self):
        self.cards = list(EVENT_DECK)
        self.discard: list[EventCard] = []
        random.shuffle(self.cards)

    def draw(self) -> EventCard:
        if not self.cards:
            self.cards = self.discard
            self.discard = []
            random.shuffle(self.cards)
        card = self.cards.pop()
        self.discard.append(card)
        return card

    def peek(self) -> EventCard:
        return self.cards[-1] if self.cards else self.discard[0]
