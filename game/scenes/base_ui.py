"""Shared UI helpers for menu scenes."""

import pygame

from game.config import COLORS, SCREEN_HEIGHT, SCREEN_WIDTH


class MenuUIMixin:
    def _init_ui(self) -> None:
        self.title_font = pygame.font.SysFont("dejavusans", 42, bold=True)
        self.font = pygame.font.SysFont("dejavusans", 22)
        self.small_font = pygame.font.SysFont("dejavusans", 18)
        self.menu_items: list[tuple[str, callable]] = []
        self.selected = 0
        self.subtitle = ""

    def _draw_background(self, surface: pygame.Surface) -> None:
        surface.fill(COLORS["bg_dark"])
        for i in range(0, SCREEN_HEIGHT, 60):
            shade = (20, 30, 50) if (i // 60) % 2 else (16, 24, 40)
            pygame.draw.rect(surface, shade, (0, i, SCREEN_WIDTH, 60))

    def _draw_header(self, surface: pygame.Surface, title: str) -> None:
        self._draw_background(surface)
        surface.blit(self.title_font.render(title, True, COLORS["accent"]), (24, 30))
        surface.blit(self.font.render(f"Stars: {self.app.profile.stars}", True, COLORS["pickup_star"]), (24, 85))
        if self.subtitle:
            surface.blit(self.small_font.render(self.subtitle, True, COLORS["text_dim"]), (24, 115))

    def _draw_menu(self, surface: pygame.Surface, start_y: int = 200) -> None:
        for i, (label, _) in enumerate(self.menu_items):
            color = COLORS["accent2"] if i == self.selected else COLORS["text"]
            prefix = "> " if i == self.selected else "  "
            surface.blit(self.font.render(prefix + label, True, color), (40, start_y + i * 42))

    def handle_menu_input(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.menu_items)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.menu_items)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.menu_items:
                    self.menu_items[self.selected][1]()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            start_y = 200
            for i, (_, action) in enumerate(self.menu_items):
                if 40 <= mx <= 400 and start_y + i * 42 <= my <= start_y + i * 42 + 36:
                    action()
                    break