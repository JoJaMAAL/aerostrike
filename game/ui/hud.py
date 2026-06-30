"""In-game HUD."""

import pygame

from game.config import COLORS, SCREEN_WIDTH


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
        bar = pygame.Surface((SCREEN_WIDTH, 36), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 120))
        surface.blit(bar, (0, 0))
        surface.blit(self.font.render(f"Stars: {stars}", True, COLORS["pickup_star"]), (10, 8))
        surface.blit(self.small_font.render(f"Time: {int(elapsed)}s", True, COLORS["text_dim"]), (140, 10))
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
            surface.blit(self.small_font.render(" ".join(icons), True, COLORS["accent"]), (260, 10))
        y = 44
        for line in objective_lines:
            surface.blit(self.small_font.render(line, True, COLORS["text_dim"]), (10, y))
            y += 18
        if boss_name and boss_hp_ratio is not None:
            bw = SCREEN_WIDTH - 40
            bx = 20
            by = surface.get_height() - 30
            pygame.draw.rect(surface, COLORS["hud_bar"], (bx, by, bw, 12), border_radius=4)
            pygame.draw.rect(surface, COLORS["boss"], (bx, by, int(bw * boss_hp_ratio), 12), border_radius=4)
            surface.blit(self.small_font.render(boss_name, True, COLORS["text"]), (bx, by - 18))