"""
main.py - Point d'entrée pour Age of Conan Solo
Lance l'écran de sélection du royaume puis démarre la partie.
"""
import sys
import pygame

from age_of_conan.game.game import GameState, Phase
from age_of_conan.ui.renderer import Renderer, SCREEN_W, SCREEN_H, BG_COLOR, PANEL_BG, HIGHLIGHT_COLOR, BUTTON_COLOR, BUTTON_HOVER, TEXT_COLOR, GRID_COLOR

KINGDOMS = [
    ("aquilonia", "Aquilonie",  (232, 212, 106), "Maîtrise militaire en plaine"),
    ("nemedia",   "Némédie",    ( 91, 163, 213), "Réseau d'espionnage renforcé"),
    ("ophir",     "Ophir",      (100, 180,  80), "Richesse marchande accrue"),
    ("stygia",    "Stygie",     (192,  48,  48), "Sorcellerie ancienne de Set"),
]


def kingdom_select_screen() -> str:
    """Affiche l'écran de sélection du royaume. Retourne l'id choisi."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Age of Conan — Choisir votre Royaume")
    clock = pygame.time.Clock()

    try:
        font_title  = pygame.font.SysFont("Georgia", 38, bold=True)
        font_large  = pygame.font.SysFont("Georgia", 24, bold=True)
        font_medium = pygame.font.SysFont("Georgia", 17)
        font_small  = pygame.font.SysFont("Georgia", 14)
    except Exception:
        font_title  = pygame.font.Font(None, 44)
        font_large  = pygame.font.Font(None, 30)
        font_medium = pygame.font.Font(None, 22)
        font_small  = pygame.font.Font(None, 18)

    selected: str | None = None
    hovered:  str | None = None

    CARD_W, CARD_H = 240, 300
    gap = 30
    total_w = 4 * CARD_W + 3 * gap
    start_x = (SCREEN_W - total_w) // 2
    card_y   = (SCREEN_H - CARD_H) // 2 + 30

    while selected is None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEMOTION:
                hovered = None
                for i, (kid, *_) in enumerate(KINGDOMS):
                    rx = start_x + i * (CARD_W + gap)
                    if pygame.Rect(rx, card_y, CARD_W, CARD_H).collidepoint(event.pos):
                        hovered = kid
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, (kid, *_) in enumerate(KINGDOMS):
                    rx = start_x + i * (CARD_W + gap)
                    if pygame.Rect(rx, card_y, CARD_W, CARD_H).collidepoint(event.pos):
                        selected = kid

        screen.fill(BG_COLOR)

        # Titre
        title = font_title.render("AGE OF CONAN", True, HIGHLIGHT_COLOR)
        screen.blit(title, title.get_rect(center=(SCREEN_W // 2, 80)))
        sub = font_medium.render("Choisissez votre Royaume", True, (180, 160, 120))
        screen.blit(sub, sub.get_rect(center=(SCREEN_W // 2, 130)))

        for i, (kid, kname, kcolor, kdesc) in enumerate(KINGDOMS):
            rx = start_x + i * (CARD_W + gap)
            is_hov = hovered == kid
            bg = tuple(min(255, c + 30) for c in PANEL_BG) if is_hov else PANEL_BG

            pygame.draw.rect(screen, bg, (rx, card_y, CARD_W, CARD_H), border_radius=12)
            border_width = 3 if is_hov else 1
            pygame.draw.rect(screen, kcolor, (rx, card_y, CARD_W, CARD_H), border_width, border_radius=12)

            # Blason coloré
            pygame.draw.circle(screen, kcolor, (rx + CARD_W // 2, card_y + 70), 45)
            pygame.draw.circle(screen, (20, 15, 10), (rx + CARD_W // 2, card_y + 70), 45, 3)
            init_surf = font_large.render(kname[0], True, (20, 15, 10))
            screen.blit(init_surf, init_surf.get_rect(center=(rx + CARD_W // 2, card_y + 70)))

            name_surf = font_large.render(kname, True, kcolor)
            screen.blit(name_surf, name_surf.get_rect(center=(rx + CARD_W // 2, card_y + 140)))

            # Description (wrap)
            words = kdesc.split()
            lines, line = [], ""
            for w in words:
                test = line + " " + w if line else w
                if font_small.size(test)[0] < CARD_W - 20:
                    line = test
                else:
                    lines.append(line); line = w
            if line: lines.append(line)
            for j, ln in enumerate(lines):
                ts = font_small.render(ln, True, TEXT_COLOR)
                screen.blit(ts, ts.get_rect(center=(rx + CARD_W // 2, card_y + 175 + j * 18)))

            # Bouton
            btn_rect = pygame.Rect(rx + 30, card_y + CARD_H - 55, CARD_W - 60, 38)
            btn_col  = kcolor if is_hov else BUTTON_COLOR
            pygame.draw.rect(screen, btn_col, btn_rect, border_radius=8)
            pygame.draw.rect(screen, GRID_COLOR, btn_rect, 1, border_radius=8)
            btn_txt  = font_medium.render("Choisir", True, (10, 8, 5) if is_hov else TEXT_COLOR)
            screen.blit(btn_txt, btn_txt.get_rect(center=btn_rect.center))

        # Légende Conan
        legend = font_small.render(
            "Solo : Vous jouez vs 1 adversaire IA  |  Durée : 4 ans  |  But : plus de Points de Victoire",
            True, (140, 130, 100))
        screen.blit(legend, legend.get_rect(center=(SCREEN_W // 2, SCREEN_H - 30)))

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()
    return selected


def main():
    print("=== Age of Conan — Mode Solo ===")

    # Sélection du royaume
    human_kingdom = kingdom_select_screen()
    print(f"Royaume choisi : {human_kingdom}")

    # Initialisation de la partie
    game = GameState(human_kingdom_id=human_kingdom, num_ai=1, total_years=4)
    game.setup()

    # Lancement du renderer
    renderer = Renderer(game)
    renderer.run()


if __name__ == "__main__":
    main()
