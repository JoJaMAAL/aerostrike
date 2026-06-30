"""Small drawing helpers for procedural Pygame polish."""

from __future__ import annotations

import pygame


def clamp_color(color: tuple[int, int, int], boost: int = 0) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c) + boost)) for c in color[:3])


def draw_glow_circle(
    surface: pygame.Surface,
    color: tuple[int, int, int],
    center: tuple[int, int],
    radius: int,
    alpha: int = 90,
    rings: int = 3,
) -> None:
    if radius <= 0:
        return
    for i in range(rings, 0, -1):
        ring_radius = radius + i * 5
        glow = pygame.Surface((ring_radius * 2 + 2, ring_radius * 2 + 2), pygame.SRCALPHA)
        ring_alpha = max(8, int(alpha / (i + 0.4)))
        pygame.draw.circle(
            glow,
            (*color[:3], ring_alpha),
            (ring_radius + 1, ring_radius + 1),
            ring_radius,
        )
        surface.blit(
            glow,
            (center[0] - ring_radius - 1, center[1] - ring_radius - 1),
            special_flags=pygame.BLEND_RGBA_ADD,
        )


def draw_streak(
    surface: pygame.Surface,
    color: tuple[int, int, int],
    start: tuple[int, int],
    end: tuple[int, int],
    width: int,
    alpha: int = 130,
) -> None:
    layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.draw.line(layer, (*color[:3], alpha), start, end, width)
    surface.blit(layer, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill: tuple[int, int, int] = (5, 10, 18),
    border: tuple[int, int, int] = (64, 196, 255),
    alpha: int = 150,
) -> None:
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*fill, alpha), panel.get_rect(), border_radius=4)
    pygame.draw.rect(
        panel,
        (*border, min(230, alpha + 40)),
        panel.get_rect(),
        1,
        border_radius=4,
    )
    surface.blit(panel, rect.topleft)
