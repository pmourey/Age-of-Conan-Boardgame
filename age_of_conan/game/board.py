"""
board.py - Carte d'Hyboria et provinces pour Age of Conan
Basé sur les règles officielles Fantasy Flight Games
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Region(Enum):
    """Grandes régions d'Hyboria"""
    AQUILONIA = "Aquilonie"
    NEMEDIA   = "Némédie"
    OPHIR     = "Ophir"
    STYGIA    = "Stygie"
    NEUTRAL   = "Territoire Neutre"


class TerrainType(Enum):
    PLAINS   = "Plaine"
    FOREST   = "Forêt"
    MOUNTAIN = "Montagne"
    DESERT   = "Désert"
    SWAMP    = "Marécage"


@dataclass
class Province:
    name: str
    region: Region
    terrain: TerrainType
    vp_value: int = 1           # Points de victoire si contrôlée
    has_city: bool = False      # +1 PV si cité
    controller: Optional[str] = None   # kingdom_id du contrôleur
    troops: dict = field(default_factory=dict)  # {kingdom_id: count}
    token_conan: bool = False

    @property
    def total_vp(self) -> int:
        return self.vp_value + (1 if self.has_city else 0)

    def add_troops(self, kingdom_id: str, count: int = 1):
        self.troops[kingdom_id] = self.troops.get(kingdom_id, 0) + count

    def remove_troops(self, kingdom_id: str, count: int = 1):
        current = self.troops.get(kingdom_id, 0)
        self.troops[kingdom_id] = max(0, current - count)
        if self.troops[kingdom_id] == 0:
            del self.troops[kingdom_id]

    def dominant_kingdom(self) -> Optional[str]:
        """Retourne le royaume avec le plus de troupes"""
        if not self.troops:
            return None
        return max(self.troops, key=self.troops.get)


# -----------------------------------------------------------------------
# Définition du plateau : 20 provinces représentant Hyboria
# Position (col, row) pour placement sur grille de rendu 5x4
# -----------------------------------------------------------------------
PROVINCES: list[Province] = [
    # --- Aquilonie (nord-ouest) ---
    Province("Tarantia",   Region.AQUILONIA, TerrainType.PLAINS,   vp_value=2, has_city=True),
    Province("Poitain",    Region.AQUILONIA, TerrainType.PLAINS,   vp_value=1),
    Province("Gunderland", Region.AQUILONIA, TerrainType.FOREST,   vp_value=1),
    Province("Bossonia",   Region.AQUILONIA, TerrainType.PLAINS,   vp_value=1),
    Province("Tauran",     Region.AQUILONIA, TerrainType.MOUNTAIN, vp_value=1),

    # --- Némédie (nord-est) ---
    Province("Belverus",   Region.NEMEDIA,   TerrainType.PLAINS,   vp_value=2, has_city=True),
    Province("Numalia",    Region.NEMEDIA,   TerrainType.PLAINS,   vp_value=1),
    Province("Phalander",  Region.NEMEDIA,   TerrainType.FOREST,   vp_value=1),
    Province("Delmia",     Region.NEMEDIA,   TerrainType.MOUNTAIN, vp_value=1),
    Province("Dinander",   Region.NEMEDIA,   TerrainType.PLAINS,   vp_value=1),

    # --- Ophir (centre) ---
    Province("Ianthe",     Region.OPHIR,     TerrainType.PLAINS,   vp_value=2, has_city=True),
    Province("Ophiria",    Region.OPHIR,     TerrainType.PLAINS,   vp_value=1),
    Province("Khorshemish",Region.OPHIR,     TerrainType.DESERT,   vp_value=1),
    Province("Anakia",     Region.OPHIR,     TerrainType.MOUNTAIN, vp_value=1),
    Province("Eldran",     Region.OPHIR,     TerrainType.PLAINS,   vp_value=1),

    # --- Stygie (sud) ---
    Province("Luxur",      Region.STYGIA,    TerrainType.DESERT,   vp_value=2, has_city=True),
    Province("Khemi",      Region.STYGIA,    TerrainType.DESERT,   vp_value=1),
    Province("Harakht",    Region.STYGIA,    TerrainType.DESERT,   vp_value=1),
    Province("Set-Ptah",   Region.STYGIA,    TerrainType.SWAMP,    vp_value=1),
    Province("Pteion",     Region.STYGIA,    TerrainType.DESERT,   vp_value=1),
]

# Positions visuelles sur la grille 5 colonnes x 4 lignes (col, row)
PROVINCE_POSITIONS: dict[str, tuple[int, int]] = {
    "Tarantia":    (0, 0), "Gunderland": (1, 0), "Belverus":   (3, 0), "Phalander": (4, 0),
    "Bossonia":    (0, 1), "Poitain":    (1, 1), "Tauran":     (2, 1), "Delmia":    (3, 1), "Dinander": (4, 1),
    "Ianthe":      (1, 2), "Ophiria":    (2, 2), "Khorshemish":(3, 2), "Numalia":   (4, 2),
    "Anakia":      (0, 3), "Eldran":     (1, 3), "Luxur":      (2, 3), "Khemi":     (3, 3),
    "Harakht":     (0, 2), "Set-Ptah":  (2, 0), "Pteion":     (4, 3),
}

# Adjacences pour les mouvements militaires
ADJACENCY: dict[str, list[str]] = {
    "Tarantia":    ["Poitain", "Gunderland", "Bossonia"],
    "Gunderland":  ["Tarantia", "Tauran", "Set-Ptah"],
    "Bossonia":    ["Tarantia", "Poitain", "Anakia"],
    "Poitain":     ["Tarantia", "Bossonia", "Ianthe"],
    "Tauran":      ["Gunderland", "Belverus", "Delmia"],
    "Belverus":    ["Tauran", "Delmia", "Phalander", "Numalia"],
    "Numalia":     ["Belverus", "Dinander", "Khorshemish"],
    "Phalander":   ["Belverus", "Dinander"],
    "Delmia":      ["Tauran", "Belverus"],
    "Dinander":    ["Belverus", "Phalander", "Numalia"],
    "Ianthe":      ["Poitain", "Ophiria", "Anakia"],
    "Ophiria":     ["Ianthe", "Anakia", "Eldran", "Khorshemish"],
    "Khorshemish": ["Ophiria", "Numalia", "Luxur"],
    "Anakia":      ["Bossonia", "Ianthe", "Ophiria", "Harakht"],
    "Eldran":      ["Ophiria", "Luxur"],
    "Luxur":       ["Khorshemish", "Eldran", "Khemi"],
    "Khemi":       ["Luxur", "Harakht", "Set-Ptah"],
    "Harakht":     ["Anakia", "Khemi", "Pteion"],
    "Set-Ptah":    ["Gunderland", "Khemi"],
    "Pteion":      ["Harakht", "Luxur"],
}

# Parcours de Conan (ordre des provinces visitées)
CONAN_TRAIL: list[str] = [
    "Tarantia", "Gunderland", "Tauran", "Belverus", "Phalander",
    "Dinander", "Numalia", "Khorshemish", "Ophiria", "Ianthe",
    "Poitain", "Bossonia", "Anakia", "Harakht", "Pteion",
    "Luxur", "Khemi", "Set-Ptah", "Eldran", "Delmia",
]


def build_province_map() -> dict[str, Province]:
    """Retourne un dict {nom: Province} pour accès rapide."""
    return {p.name: p for p in PROVINCES}
