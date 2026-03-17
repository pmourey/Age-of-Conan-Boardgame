"""
dice.py - Mécaniques de dés pour Age of Conan
Les dés ont 6 faces : Épée, Couronne, Crâne, Étoile, Serpent, Conan
"""
import random
from enum import Enum
from dataclasses import dataclass, field


class DieFace(Enum):
    """Les 6 faces d'un dé Age of Conan"""
    SWORD   = "Épée"      # Action militaire (conquête)
    CROWN   = "Couronne"  # Intrigue (cartes intrigue, alliés)
    SKULL   = "Crâne"     # Sorcellerie (cartes sorcellerie)
    STAR    = "Étoile"    # Commerce (or)
    SERPENT = "Serpent"   # Sorcellerie avancée / Stygie
    CONAN   = "Conan"     # Active les capacités de Conan

# Distribution des faces sur un dé standard
DIE_FACES = [
    DieFace.SWORD, DieFace.SWORD,   # 2/6
    DieFace.CROWN, DieFace.CROWN,   # 2/6
    DieFace.STAR,                   # 1/6
    DieFace.SKULL,                  # 1/6 (devient SERPENT pour Stygie, CONAN rare)
]

# Chaque royaume a une distribution légèrement différente
KINGDOM_DIE_FACES: dict[str, list[DieFace]] = {
    "aquilonia": [DieFace.SWORD, DieFace.SWORD, DieFace.CROWN, DieFace.CROWN, DieFace.STAR,   DieFace.CONAN],
    "nemedia":   [DieFace.SWORD, DieFace.CROWN, DieFace.CROWN, DieFace.CROWN, DieFace.STAR,   DieFace.CONAN],
    "ophir":     [DieFace.SWORD, DieFace.CROWN, DieFace.CROWN, DieFace.STAR,  DieFace.STAR,   DieFace.CONAN],
    "stygia":    [DieFace.SWORD, DieFace.CROWN, DieFace.SKULL, DieFace.SKULL, DieFace.SERPENT, DieFace.CONAN],
    "computer":  [DieFace.SWORD, DieFace.SWORD, DieFace.CROWN, DieFace.CROWN, DieFace.STAR,   DieFace.CONAN],
}


@dataclass
class DicePool:
    """Représente un pool de dés pour un joueur"""
    kingdom_id: str
    dice_count: int = 5

    def roll(self) -> list[DieFace]:
        """Lance tous les dés et retourne les résultats"""
        faces = KINGDOM_DIE_FACES.get(self.kingdom_id, DIE_FACES)
        return [random.choice(faces) for _ in range(self.dice_count)]

    def reroll(self, results: list[DieFace], indices: list[int]) -> list[DieFace]:
        """Relance les dés aux indices spécifiés (si le joueur a un bonus de relance)"""
        faces = KINGDOM_DIE_FACES.get(self.kingdom_id, DIE_FACES)
        new_results = list(results)
        for i in indices:
            new_results[i] = random.choice(faces)
        return new_results


@dataclass
class DiceAllocation:
    """Répartition des dés alloués aux différentes actions"""
    swords:   int = 0  # Actions militaires
    crowns:   int = 0  # Actions d'intrigue
    stars:    int = 0  # Actions de commerce
    skulls:   int = 0  # Actions de sorcellerie
    serpents: int = 0  # Actions spéciales Stygie
    conan:    int = 0  # Activation de Conan

    @classmethod
    def from_roll(cls, roll: list[DieFace]) -> "DiceAllocation":
        alloc = cls()
        for face in roll:
            if face == DieFace.SWORD:    alloc.swords   += 1
            elif face == DieFace.CROWN:  alloc.crowns   += 1
            elif face == DieFace.STAR:   alloc.stars    += 1
            elif face == DieFace.SKULL:  alloc.skulls   += 1
            elif face == DieFace.SERPENT:alloc.serpents += 1
            elif face == DieFace.CONAN:  alloc.conan    += 1
        return alloc

    def total(self) -> int:
        return self.swords + self.crowns + self.stars + self.skulls + self.serpents + self.conan

    def summary(self) -> str:
        parts = []
        if self.swords:   parts.append(f"{self.swords}x Épée")
        if self.crowns:   parts.append(f"{self.crowns}x Couronne")
        if self.stars:    parts.append(f"{self.stars}x Étoile")
        if self.skulls:   parts.append(f"{self.skulls}x Crâne")
        if self.serpents: parts.append(f"{self.serpents}x Serpent")
        if self.conan:    parts.append(f"{self.conan}x Conan")
        return ", ".join(parts) if parts else "aucun résultat"
