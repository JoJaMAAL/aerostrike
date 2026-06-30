"""Rescue zone survivor."""

import pygame

from game.entities.entity import Entity


class Survivor(Entity):
    def __init__(
        self,
        x: float,
        y: float,
        required_hover_time: float = 1.5,
        zone_radius: float = 55,
        reward_stars: int = 5,
    ) -> None:
        super().__init__(x, y, radius=12, team="neutral", layer="pickup")
        self.type = "survivor"
        self.required_hover_time = required_hover_time
        self.zone_radius = zone_radius
        self.reward_stars = reward_stars
        self.rescue_progress = 0.0
        self.rescued = False
        self.color = (255, 200, 100)

    def update(self, dt: float) -> None:
        super().update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active or self.rescued:
            return
        x, y = int(self.position.x), int(self.position.y)
        pygame.draw.circle(surface, (80, 200, 255, 40), (x, y), int(self.zone_radius), 1)
        pygame.draw.circle(surface, self.color, (x, y), 10)
        pygame.draw.circle(surface, (255, 255, 255), (x, y), 10, 1)
        if self.rescue_progress > 0:
            arc = int(360 * (self.rescue_progress / self.required_hover_time))
            if arc > 0:
                pygame.draw.arc(
                    surface,
                    (80, 255, 140),
                    (x - 18, y - 18, 36, 36),
                    -1.57,
                    -1.57 + (arc / 360) * 6.28,
                    3,
                )