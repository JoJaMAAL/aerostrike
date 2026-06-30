"""In-game HUD."""

import pygame

from game.config import COLORS, SCREEN_WIDTH
from game.ui.rendering import draw_panel


class HUD:
    def __init__(self) -> None:
        self.font = None
        self.small_font = None

    def init_fonts(self) -> None:
        self.font = pygame.font.SysFont("dejavusans", 20)
        self.small_font = pygame.font.SysFont("dejavusans", 16)

    def draw(
        self,
        surface: pygame.Surface,
        stars: int,
        objective_lines: list[str],
        boss_name: str | None = None,
        boss_hp_ratio: float | None = None,
        bomb_count: int = 0,
        shield_active: bool = False,
        laser_active: bool = False,
        side_shield_active: bool = False,
        elapsed: float = 0,
    ) -> None:
        if not self.font:
            self.init_fonts()
        draw_panel(
            surface,
            pygame.Rect(8, 8, SCREEN_WIDTH - 16, 42),
            fill=(4, 9, 18),
            border=(44, 145, 220),
            alpha=165,
        )
        surface.blit(self.font.render(f"{stars:06d}", True, COLORS["pickup_star"]), (18, 18))
        surface.blit(self.small_font.render(f"{int(elapsed):03d}s", True, COLORS["text_dim"]), (120, 21))
        icons = []
        if shield_active:
            icons.append("SHD")
        if side_shield_active:
            icons.append("SDRN")  # Side Drone Shield
        if laser_active:
            icons.append("LSR")
        if bomb_count:
            icons.append(f"BMBx{bomb_count}")
        if icons:
            surface.blit(self.small_font.render(" ".join(icons), True, COLORS["accent"]), (188, 21))
        has_boss = boss_name and boss_hp_ratio is not None
        objective_summary = "  ".join(
            line.replace("Enemies:", "E")
            .replace("Rescued:", "R")
            .replace("Stars:", "S")
            .replace("No Hit:", "HIT")
            for line in objective_lines
        )
        surface.blit(self.small_font.render(objective_summary, True, COLORS["text_dim"]), (18, 39))
        if has_boss:
            bw = SCREEN_WIDTH - 40
            bx = 20
            by = 58
            pygame.draw.rect(surface, (16, 18, 30), (bx, by, bw, 14), border_radius=5)
            pygame.draw.rect(surface, COLORS["boss"], (bx, by, int(bw * boss_hp_ratio), 14), border_radius=5)
            pygame.draw.rect(surface, (255, 220, 255), (bx, by, bw, 14), 1, border_radius=5)
            surface.blit(self.small_font.render(boss_name.upper(), True, COLORS["text"]), (bx, by + 16))
