"""Themed parallax background renderer."""

from __future__ import annotations

import math

import pygame

from game.ui.rendering import draw_glow_circle


class ThemedBackground:
    def __init__(self, stage: dict) -> None:
        self.stage = stage
        self.theme = stage.get("theme", "coast")
        self.base = tuple(stage.get("background_color", [20, 40, 70]))

    def draw(self, surface: pygame.Surface, offset_y: float) -> None:
        w, h = surface.get_size()
        self._draw_gradient(surface, w, h)
        self._draw_far_particles(surface, w, h, offset_y)
        ground_y = int(h * 0.62)
        if self.theme == "city":
            self._draw_city(surface, w, h, ground_y, offset_y)
        elif self.theme == "space":
            self._draw_space(surface, w, h, offset_y)
        elif self.theme == "water":
            self._draw_water(surface, w, h, ground_y, offset_y)
        elif self.theme == "asteroid":
            self._draw_asteroid(surface, w, h, ground_y, offset_y)
        elif self.theme == "sun":
            self._draw_sun(surface, w, h, ground_y, offset_y)
        elif self.theme == "gun":
            self._draw_gun_field(surface, w, h, ground_y, offset_y)
        else:
            self._draw_coast(surface, w, h, ground_y, offset_y)
        self._draw_atmosphere(surface, w, h, offset_y)
        self._draw_vignette(surface, w, h)

    def _draw_gradient(self, surface: pygame.Surface, w: int, h: int) -> None:
        r0, g0, b0 = self.base
        for y in range(h):
            t = y / h
            color = (
                int(r0 * (0.45 + t * 0.55)),
                int(g0 * (0.45 + t * 0.50)),
                int(b0 * (0.55 + t * 0.45)),
            )
            pygame.draw.line(surface, color, (0, y), (w, y))

    def _draw_far_particles(self, surface: pygame.Surface, w: int, h: int, offset: float) -> None:
        color = (180, 215, 255) if self.theme != "sun" else (255, 220, 130)
        for i in range(42):
            x = (i * 73 + int(offset * 0.13)) % w
            y = (i * 41 + int(offset * (0.18 + (i % 4) * 0.03))) % h
            radius = 1 if i % 7 else 2
            pygame.draw.circle(surface, color, (x, y), radius)

    def _draw_city(self, surface: pygame.Surface, w: int, h: int, gy: int, offset: float) -> None:
        pygame.draw.rect(surface, (16, 15, 24), (0, gy, w, h - gy))
        layers = (
            (0.35, (24, 25, 38), 19),
            (0.72, (31, 31, 45), 41),
            (1.05, (38, 36, 48), 67),
        )
        for layer_index, (speed, shade, seed) in enumerate(layers):
            off = int(offset * speed) % 92
            for i in range(-1, 8):
                bw = 38 + ((i + layer_index) % 4) * 8
                bh = 70 + ((i * 29 + seed) % 130)
                x = i * 72 - off + layer_index * 19
                pygame.draw.rect(surface, shade, (x, gy - bh, bw, bh))
                if layer_index == 2:
                    for yy in range(gy - bh + 12, gy - 8, 16):
                        pygame.draw.rect(surface, (255, 190, 85), (x + 8, yy, 4, 3))

    def _draw_space(self, surface: pygame.Surface, w: int, h: int, offset: float) -> None:
        draw_glow_circle(surface, (80, 110, 220), (int(w * 0.75), int(h * 0.22)), 58, 35, 4)
        for i in range(8):
            x = (i * 97 + int(offset * 0.45)) % w
            y = 80 + (i * 47) % 420
            pygame.draw.line(surface, (145, 180, 255), (x - 20, y - 3), (x + 8, y + 1), 1)

    def _draw_water(self, surface: pygame.Surface, w: int, h: int, gy: int, offset: float) -> None:
        pygame.draw.rect(surface, (8, 34, 66), (0, gy, w, h - gy))
        for k in range(9):
            y = gy + k * 12
            for x in range(0, w, 8):
                wave = math.sin((x + offset * 0.9 + k * 18) * 0.045) * 4
                pygame.draw.circle(surface, (30, 95, 125), (x, int(y + wave)), 2)

    def _draw_asteroid(self, surface: pygame.Surface, w: int, h: int, gy: int, offset: float) -> None:
        pygame.draw.rect(surface, (26, 25, 30), (0, gy, w, h - gy))
        for i in range(12):
            x = (i * 59 + int(offset * 0.85)) % (w + 40) - 20
            y = gy - 80 + (i * 31) % 180
            size = 9 + (i % 5) * 5
            pygame.draw.ellipse(surface, (76, 68, 58), (x, y, size + 6, size))
            pygame.draw.ellipse(surface, (39, 36, 34), (x + 3, y + 3, size, max(3, size - 5)))

    def _draw_sun(self, surface: pygame.Surface, w: int, h: int, gy: int, offset: float) -> None:
        pygame.draw.rect(surface, (74, 22, 8), (0, gy, w, h - gy))
        for i in range(6):
            y = gy - 70 + i * 24
            pygame.draw.ellipse(surface, (210, 75, 22), (-40, y, w + 80, 42))
        for i in range(18):
            x = (i * 37 + int(offset * 1.4)) % w
            y = gy - 30 + (i * 17) % 140
            draw_glow_circle(surface, (255, 185, 70), (x, y), 4, 50, 2)

    def _draw_gun_field(self, surface: pygame.Surface, w: int, h: int, gy: int, offset: float) -> None:
        pygame.draw.rect(surface, (34, 37, 43), (0, gy, w, h - gy))
        off = int(offset) % 88
        for i in range(-1, 7):
            x = i * 84 - off
            pygame.draw.rect(surface, (54, 58, 67), (x, gy - 28, 42, 36))
            pygame.draw.rect(surface, (86, 88, 92), (x + 8, gy - 48, 5, 20))
            pygame.draw.rect(surface, (86, 88, 92), (x + 28, gy - 48, 5, 20))
            draw_glow_circle(surface, (255, 90, 45), (x + 21, gy - 14), 4, 55, 2)

    def _draw_coast(self, surface: pygame.Surface, w: int, h: int, gy: int, offset: float) -> None:
        pygame.draw.rect(surface, (14, 48, 62), (0, gy, w, h - gy))
        for k in range(7):
            y = gy + 6 + k * 10
            for x in range(0, w, 6):
                wave = math.sin((x + offset + k * 33) * 0.04) * 3
                pygame.draw.circle(surface, (38, 92, 104), (x, int(y + wave)), 1)
        off = int(offset * 0.8) % 74
        for i in range(-1, 8):
            x = i * 74 - off
            pygame.draw.rect(surface, (38, 58, 52), (x, gy - 18, 34, 24))
            pygame.draw.line(surface, (20, 30, 28), (x + 5, gy - 12), (x + 27, gy - 5), 1)

    def _draw_atmosphere(self, surface: pygame.Surface, w: int, h: int, offset: float) -> None:
        line_color = (70, 110, 140) if self.theme not in ("sun", "gun") else (160, 95, 55)
        for i in range(5):
            y = int((offset * (0.35 + i * 0.08) + i * 139) % h)
            pygame.draw.line(surface, line_color, (0, y), (w, y + 18), 1)

    def _draw_vignette(self, surface: pygame.Surface, w: int, h: int) -> None:
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(overlay, (0, 0, 0, 36), (0, 0, w, 28))
        pygame.draw.rect(overlay, (0, 0, 0, 46), (0, h - 42, w, 42))
        pygame.draw.rect(overlay, (0, 0, 0, 32), (0, 0, 18, h))
        pygame.draw.rect(overlay, (0, 0, 0, 32), (w - 18, 0, 18, h))
        surface.blit(overlay, (0, 0))
