"""
renderer.py - Interface Pygame pour Age of Conan
Gère l'affichage du plateau, des panneaux, et les interactions souris/clavier.
"""
import pygame
import math
from typing import Optional

from ..game.game import GameState, Phase, ActionType
from ..game.board import PROVINCE_POSITIONS, Region

# -----------------------------------------------------------------------
# Constantes de mise en page
# -----------------------------------------------------------------------
SCREEN_W, SCREEN_H = 1280, 800

BOARD_X, BOARD_Y   = 20, 80
CELL_W, CELL_H     = 160, 110
COLS, ROWS         = 5, 4

PANEL_LEFT_X       = 20
PANEL_LEFT_W       = 160
LOG_X              = BOARD_X + COLS * CELL_W + 20
LOG_Y              = 80
LOG_W              = SCREEN_W - LOG_X - 10
LOG_H              = SCREEN_H - LOG_Y - 10

UI_BAR_H           = 75

# Couleurs
BG_COLOR           = (25,  20,  15)
GRID_COLOR         = (60,  50,  40)
TEXT_COLOR         = (230, 220, 200)
HIGHLIGHT_COLOR    = (255, 220,  60)
CONAN_COLOR        = (255, 165,   0)
NEUTRAL_COLOR      = (100,  90,  80)
PANEL_BG           = (35,  30,  25)
BUTTON_COLOR       = (70,  60,  50)
BUTTON_HOVER       = (100,  85,  65)
BUTTON_ACTIVE      = (140, 110,  50)
SELECTED_BORDER    = (255, 240, 100)
LOG_BG             = (20,  18,  14)
LOG_BORDER         = (80,  70,  55)
PHASE_COLOR        = (180, 160, 120)

TERRAIN_COLORS = {
    "Plaine":    (170, 185, 100),
    "Forêt":     ( 60, 110,  60),
    "Montagne":  (130, 120, 110),
    "Désert":    (210, 185, 100),
    "Marécage":  ( 70, 100,  80),
}

PHASE_LABELS = {
    Phase.EVENT:   "ÉVÉNEMENT",
    Phase.CONAN:   "MOUVEMENT DE CONAN",
    Phase.ACTION:  "ACTIONS",
    Phase.SCORING: "DÉCOMPTE",
    Phase.END:     "FIN DE PARTIE",
    Phase.SETUP:   "MISE EN PLACE",
}


class Button:
    def __init__(self, rect: pygame.Rect, label: str, action=None, enabled: bool = True):
        self.rect   = rect
        self.label  = label
        self.action = action
        self.enabled = enabled
        self.hovered = False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font):
        color = BUTTON_COLOR
        if not self.enabled:
            color = (45, 40, 35)
        elif self.hovered:
            color = BUTTON_HOVER
        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        pygame.draw.rect(surface, GRID_COLOR, self.rect, 1, border_radius=6)
        text_col = TEXT_COLOR if self.enabled else (100, 90, 80)
        txt = font.render(self.label, True, text_col)
        surface.blit(txt, txt.get_rect(center=self.rect.center))

    def handle_event(self, event: pygame.event.Event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.enabled and self.rect.collidepoint(event.pos) and self.action:
                self.action()


class Renderer:
    def __init__(self, game: GameState):
        self.game  = game
        self.screen: Optional[pygame.Surface] = None
        self.clock  = pygame.time.Clock()
        self.fonts: dict[str, pygame.font.Font] = {}
        self.buttons: list[Button] = []

        self.selected_province: Optional[str] = None
        self.selected_card_idx:  Optional[int] = None
        self.show_end_screen = False
        self.messages: list[str] = []     # messages flottants récents
        self.dice_display: str = ""

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------
    def init(self):
        pygame.init()
        pygame.display.set_caption("Age of Conan — Solo")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))

        try:
            self.fonts["small"]  = pygame.font.SysFont("Georgia", 13)
            self.fonts["medium"] = pygame.font.SysFont("Georgia", 16)
            self.fonts["large"]  = pygame.font.SysFont("Georgia", 22, bold=True)
            self.fonts["title"]  = pygame.font.SysFont("Georgia", 32, bold=True)
        except Exception:
            self.fonts["small"]  = pygame.font.Font(None, 16)
            self.fonts["medium"] = pygame.font.Font(None, 20)
            self.fonts["large"]  = pygame.font.Font(None, 26)
            self.fonts["title"]  = pygame.font.Font(None, 38)

        self._build_buttons()

    def _build_buttons(self):
        self.buttons.clear()
        game = self.game
        is_human = game.is_human_turn()
        has_rolled = game.current_kingdom() and game.current_kingdom().allocation is not None

        y0 = SCREEN_H - UI_BAR_H + 8
        bw, bh = 140, 40

        def make_btn(x, label, action, enabled=True):
            return Button(pygame.Rect(x, y0, bw, bh), label, action, enabled)

        if game.phase == Phase.EVENT:
            self.buttons.append(make_btn(20, "Résoudre Événmt", self._advance))
        elif game.phase == Phase.CONAN:
            self.buttons.append(make_btn(20, "Déplacer Conan", self._advance))
        elif game.phase == Phase.ACTION:
            if is_human:
                if not has_rolled:
                    self.buttons.append(make_btn(20,  "Lancer les dés",   self._roll_dice))
                else:
                    self.buttons.append(make_btn(20,  "Attaque Militaire", self._action_military, bool(self.selected_province)))
                    self.buttons.append(make_btn(175, "Intrigue",          self._action_intrigue))
                    self.buttons.append(make_btn(330, "Commerce",          self._action_trade))
                    self.buttons.append(make_btn(485, "Sorcellerie",       self._action_sorcery))
                    self.buttons.append(make_btn(640, "Activer Conan",     self._action_conan))
                    self.buttons.append(make_btn(795, "Passer",            self._action_pass))
        elif game.phase == Phase.SCORING:
            self.buttons.append(make_btn(20, "Décompter",  self._advance))
        elif game.phase == Phase.END:
            self.buttons.append(make_btn(20, "Quitter",    pygame.quit))

    # ------------------------------------------------------------------
    # Boucle principale
    # ------------------------------------------------------------------
    def run(self):
        self.init()
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                self._handle_event(event)

            self._collect_pending_messages()
            self._draw()
            pygame.display.flip()
            self.clock.tick(30)

        pygame.quit()

    def _handle_event(self, event: pygame.event.Event):
        for btn in self.buttons:
            btn.handle_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_board_click(event.pos)

    def _handle_board_click(self, pos):
        for pname, (col, row) in PROVINCE_POSITIONS.items():
            rx = BOARD_X + col * CELL_W
            ry = BOARD_Y + row * CELL_H
            rect = pygame.Rect(rx, ry, CELL_W - 4, CELL_H - 4)
            if rect.collidepoint(pos):
                self.selected_province = pname if self.selected_province != pname else None
                self.game.selected_province = self.selected_province
                self._build_buttons()
                break

    def _collect_pending_messages(self):
        while self.game.pending_messages:
            msg = self.game.pending_messages.pop(0)
            self.messages.append(msg)
            if len(self.messages) > 50:
                self.messages.pop(0)

    # ------------------------------------------------------------------
    # Actions boutons
    # ------------------------------------------------------------------
    def _advance(self):
        self.game.advance_phase()
        # Tour IA automatique pendant ACTION
        if self.game.phase == Phase.ACTION and not self.game.is_human_turn():
            self._run_ai_turns()
        self._build_buttons()

    def _run_ai_turns(self):
        while self.game.phase == Phase.ACTION and not self.game.is_human_turn():
            kid = self.game.turn_order[self.game.current_kingdom_idx]
            msgs = self.game.execute_ai_turn(kid)
            self.messages.extend(msgs)
            self.game.advance_phase()  # passe au suivant

    def _roll_dice(self):
        alloc = self.game.roll_for_current_kingdom()
        if alloc:
            self.dice_display = alloc.summary()
            self.messages.append(f"Lancé: {self.dice_display}")
        self._build_buttons()

    def _action_military(self):
        if not self.selected_province:
            self.messages.append("Sélectionnez une province cible.")
            return
        msg = self.game.execute_human_action(ActionType.MILITARY, province=self.selected_province)
        self.messages.append(msg)
        self.selected_province = None
        self.game.selected_province = None
        self.game.advance_phase()
        self._run_ai_turns()
        self._build_buttons()

    def _action_intrigue(self):
        msg = self.game.execute_human_action(ActionType.INTRIGUE, card_idx=0)
        self.messages.append(msg)
        self.game.advance_phase()
        self._run_ai_turns()
        self._build_buttons()

    def _action_trade(self):
        msg = self.game.execute_human_action(ActionType.TRADE)
        self.messages.append(msg)
        self.game.advance_phase()
        self._run_ai_turns()
        self._build_buttons()

    def _action_sorcery(self):
        msg = self.game.execute_human_action(ActionType.SORCERY, card_idx=0)
        self.messages.append(msg)
        self.game.advance_phase()
        self._run_ai_turns()
        self._build_buttons()

    def _action_conan(self):
        msg = self.game.execute_human_action(ActionType.CONAN)
        self.messages.append(msg)
        self.game.advance_phase()
        self._run_ai_turns()
        self._build_buttons()

    def _action_pass(self):
        msg = self.game.execute_human_action(ActionType.PASS)
        self.messages.append(msg)
        self.game.advance_phase()
        self._run_ai_turns()
        self._build_buttons()

    # ------------------------------------------------------------------
    # Dessin
    # ------------------------------------------------------------------
    def _draw(self):
        s = self.screen
        s.fill(BG_COLOR)

        self._draw_title_bar()
        self._draw_board()
        self._draw_log_panel()
        self._draw_ui_bar()
        self._draw_kingdom_panel()

        if self.game.phase == Phase.END:
            self._draw_end_screen()

    def _draw_title_bar(self):
        s = self.screen
        pygame.draw.rect(s, PANEL_BG, (0, 0, SCREEN_W, 75))
        title = self.fonts["title"].render("AGE OF CONAN", True, HIGHLIGHT_COLOR)
        s.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 10))

        phase_txt = PHASE_LABELS.get(self.game.phase, "")
        phase_surf = self.fonts["medium"].render(
            f"Année {self.game.year}/{self.game.total_years}  |  {phase_txt}", True, PHASE_COLOR)
        s.blit(phase_surf, (SCREEN_W // 2 - phase_surf.get_width() // 2, 48))

        # Événement courant
        if self.game.current_event and self.game.phase in (Phase.CONAN, Phase.ACTION):
            ev = self.fonts["small"].render(
                f"Événement: {self.game.current_event.title}", True, (180, 160, 120))
            s.blit(ev, (10, 55))

    def _draw_board(self):
        s = self.screen
        conan_prov = self.game.conan_province_name()

        for pname, (col, row) in PROVINCE_POSITIONS.items():
            prov = self.game.board.get(pname)
            if not prov:
                continue

            rx = BOARD_X + col * CELL_W
            ry = BOARD_Y + row * CELL_H
            rect = pygame.Rect(rx + 2, ry + 2, CELL_W - 6, CELL_H - 6)

            # Couleur de fond selon terrain
            bg = TERRAIN_COLORS.get(prov.terrain.value, (100, 100, 100))

            # Si contrôlée, teinte avec la couleur du royaume
            if prov.controller and prov.controller in self.game.kingdoms:
                kcolor = self.game.kingdoms[prov.controller].color
                bg = self._blend(bg, kcolor, 0.45)

            pygame.draw.rect(s, bg, rect, border_radius=8)

            # Bordure sélectionnée
            if pname == self.selected_province:
                pygame.draw.rect(s, SELECTED_BORDER, rect, 3, border_radius=8)
            else:
                pygame.draw.rect(s, GRID_COLOR, rect, 1, border_radius=8)

            # Nom de la province
            name_surf = self.fonts["small"].render(pname, True, (10, 8, 5))
            s.blit(name_surf, (rx + 6, ry + 6))

            # Cité
            if prov.has_city:
                city_txt = self.fonts["small"].render("🏰", True, (80, 50, 20))
                s.blit(city_txt, (rx + CELL_W - 28, ry + 6))

            # Troupes
            ty = ry + 30
            for kid, count in prov.troops.items():
                if kid in self.game.kingdoms and count > 0:
                    kcolor = self.game.kingdoms[kid].color
                    troop_str = f"{'★' * min(count, 5)}{'+' if count > 5 else ''} {count}"
                    ts = self.fonts["small"].render(troop_str, True, kcolor)
                    pygame.draw.rect(s, (0, 0, 0, 120), (rx + 4, ty - 1, ts.get_width() + 4, ts.get_height() + 2))
                    s.blit(ts, (rx + 6, ty))
                    ty += 18

            # Token Conan
            if pname == conan_prov:
                conan_surf = self.fonts["medium"].render("C", True, CONAN_COLOR)
                cx = rx + CELL_W - 22
                cy = ry + CELL_H - 28
                pygame.draw.circle(s, (0, 0, 0), (cx + 7, cy + 8), 11)
                pygame.draw.circle(s, CONAN_COLOR, (cx + 7, cy + 8), 9, 2)
                s.blit(conan_surf, (cx + 1, cy))

            # PV valeur
            vp_surf = self.fonts["small"].render(f"{prov.total_vp}PV", True, (200, 200, 160))
            s.blit(vp_surf, (rx + CELL_W - 38, ry + CELL_H - 22))

    def _draw_kingdom_panel(self):
        """Panneau de statut des royaumes à gauche"""
        s = self.screen
        px = LOG_X
        py = LOG_Y
        # Reuse left side
        px = 20
        py = BOARD_Y + ROWS * CELL_H + 10

        for i, (kid, k) in enumerate(self.game.kingdoms.items()):
            x = 20 + i * 200
            y = py
            rect = pygame.Rect(x, y, 190, 60)
            color = k.color
            bg = self._blend(color, (30, 25, 20), 0.6)

            is_current = (
                self.game.phase == Phase.ACTION
                and self.game.current_kingdom() == k
            )
            pygame.draw.rect(s, bg, rect, border_radius=6)
            border_col = HIGHLIGHT_COLOR if is_current else GRID_COLOR
            pygame.draw.rect(s, border_col, rect, 2 if is_current else 1, border_radius=6)

            name_surf = self.fonts["medium"].render(k.name + (" (toi)" if k.is_human else " (IA)"), True, color)
            s.blit(name_surf, (x + 6, y + 4))

            stats = f"PV: {k.victory_points}  Or: {k.gold}  Troupes: {k.troops_reserve}"
            stats_surf = self.fonts["small"].render(stats, True, TEXT_COLOR)
            s.blit(stats_surf, (x + 6, y + 24))

            cards = f"Intrigue: {len(k.intrigue_cards)}  Sorts: {len(k.sorcery_cards)}"
            cards_surf = self.fonts["small"].render(cards, True, (160, 145, 120))
            s.blit(cards_surf, (x + 6, y + 42))

    def _draw_log_panel(self):
        s = self.screen
        rect = pygame.Rect(LOG_X, LOG_Y, LOG_W, LOG_H - 120)
        pygame.draw.rect(s, LOG_BG, rect, border_radius=6)
        pygame.draw.rect(s, LOG_BORDER, rect, 1, border_radius=6)

        title = self.fonts["medium"].render("Journal de Jeu", True, HIGHLIGHT_COLOR)
        s.blit(title, (LOG_X + 8, LOG_Y + 6))

        # Événement courant
        if self.game.current_event:
            ev = self.game.current_event
            ey = LOG_Y + 28
            ev_title = self.fonts["small"].render(f"► {ev.title}", True, CONAN_COLOR)
            s.blit(ev_title, (LOG_X + 8, ey))
            desc = self._wrap_text(ev.description, LOG_W - 20, self.fonts["small"])
            for j, line in enumerate(desc[:2]):
                surf = self.fonts["small"].render(line, True, (170, 155, 120))
                s.blit(surf, (LOG_X + 12, ey + 16 + j * 15))

        # Messages récents
        recent = self.messages[-20:]
        for i, msg in enumerate(recent):
            y = LOG_Y + 85 + i * 16
            if y + 14 > LOG_Y + LOG_H - 130:
                break
            lines = self._wrap_text(msg, LOG_W - 16, self.fonts["small"])
            for line in lines[:1]:
                txt = self.fonts["small"].render(line, True, TEXT_COLOR)
                s.blit(txt, (LOG_X + 8, y))

        # Dés actuels
        if self.dice_display and self.game.phase == Phase.ACTION:
            dy = LOG_Y + LOG_H - 150
            ds = self.fonts["medium"].render(f"Dés: {self.dice_display}", True, HIGHLIGHT_COLOR)
            s.blit(ds, (LOG_X + 8, dy))

        # Province sélectionnée
        if self.selected_province and self.selected_province in self.game.board:
            prov = self.game.board[self.selected_province]
            sy = LOG_Y + LOG_H - 128
            sel_txt = self.fonts["medium"].render(
                f"Cible: {self.selected_province}", True, SELECTED_BORDER)
            s.blit(sel_txt, (LOG_X + 8, sy))
            info = f"Terrain: {prov.terrain.value}  PV: {prov.total_vp}"
            info_surf = self.fonts["small"].render(info, True, TEXT_COLOR)
            s.blit(info_surf, (LOG_X + 8, sy + 18))

    def _draw_ui_bar(self):
        s = self.screen
        pygame.draw.rect(s, PANEL_BG, (0, SCREEN_H - UI_BAR_H, SCREEN_W, UI_BAR_H))
        pygame.draw.line(s, GRID_COLOR, (0, SCREEN_H - UI_BAR_H), (SCREEN_W, SCREEN_H - UI_BAR_H))
        for btn in self.buttons:
            btn.draw(s, self.fonts["small"])

    def _draw_end_screen(self):
        s = self.screen
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        s.blit(overlay, (0, 0))

        cx, cy = SCREEN_W // 2, SCREEN_H // 2 - 80
        winner = self.game.get_winner()

        title = self.fonts["title"].render("PARTIE TERMINÉE", True, HIGHLIGHT_COLOR)
        s.blit(title, title.get_rect(center=(cx, cy)))

        if winner:
            wt = self.fonts["large"].render(
                f"Vainqueur : {winner.name} avec {winner.victory_points} PV !",
                True, winner.color)
            s.blit(wt, wt.get_rect(center=(cx, cy + 50)))

        rankings = self.game.get_rankings()
        for i, (k, vp) in enumerate(rankings):
            rt = self.fonts["medium"].render(
                f"{'🥇' if i == 0 else '  '} {i+1}. {k.name}: {vp} PV", True, k.color)
            s.blit(rt, rt.get_rect(center=(cx, cy + 100 + i * 30)))

    # ------------------------------------------------------------------
    # Utilitaires
    # ------------------------------------------------------------------
    @staticmethod
    def _blend(c1, c2, t: float) -> tuple[int, int, int]:
        return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))

    @staticmethod
    def _wrap_text(text: str, max_width: int, font: pygame.font.Font) -> list[str]:
        words = text.split()
        lines, current = [], ""
        for word in words:
            test = current + " " + word if current else word
            if font.size(test)[0] <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines
