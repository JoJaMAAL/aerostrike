"""Collectible pickups."""

import pygame

from game.entities.entity import Entity


class Pickup(Entity):
    COLORS = {
        "stars": (255, 220, 80),
        "health": (80, 255, 120),
        "weapon_upgrade": (180, 120, 255),
        "power_core": (255, 80, 200),
        "side_shield": (80, 220, 255),
        "laser": (100, 255, 255),
        "shield": (100, 180, 255),
        "bomb": (255, 100, 60),
        "card_box": (255, 180, 255),
        "ship_part": (180, 200, 255),
    }

    def __init__(self, pickup_type: str, x: float, y: float, value: int = 1) -> None:
        super().__init__(x, y, radius=10, team="neutral", layer="pickup")
        self.type = "pickup"
        self.pickup_type = pickup_type
        self.value = value
        self.magnetizable = pickup_type != "human"
        self.lifetime = 30.0
        self.age = 0.0
        self.color = self.COLORS.get(pickup_type, (200, 200, 200))
        self.collected = False

    def update(self, dt: float) -> None:
        super().update(dt)
        self.age += dt
        if self.age > self.lifetime:
            self.active = False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        x, y = int(self.position.x), int(self.position.y)
        if self.pickup_type == "stars":
            # Brighter multi-point star (SkyForce powerup vibe)
            pygame.draw.circle(surface, (255, 255, 150), (x, y), 4)
            points = [
                (x, y - 11), (x + 3, y - 3), (x + 11, y - 3), (x + 5, y + 2),
                (x + 8, y + 11), (x, y + 6), (x - 8, y + 11), (x - 5, y + 2),
                (x - 11, y - 3), (x - 3, y - 3),
            ]
            pygame.draw.polygon(surface, self.color, points)
            pygame.draw.polygon(surface, (255, 255, 220), [(x-2,y-4),(x+2,y-4),(x,y+1)])
        elif self.pickup_type == "power_core":
            # Powerful glowing orb - pulsing powerup
            pygame.draw.circle(surface, (255, 255, 255), (x, y), 12)
            pygame.draw.circle(surface, (255, 60, 180), (x, y), 9)
            pygame.draw.circle(surface, (255, 220, 80), (x, y), 5)
            # Energy rings
            pygame.draw.circle(surface, (255, 100, 200), (x, y), 14, 2)
        elif self.pickup_type == "weapon_upgrade":
            # Weapon powerup - looks like upgrade chip / energy cell
            pygame.draw.rect(surface, (160, 100, 220), (x-6, y-5, 12, 10), border_radius=2)
            pygame.draw.rect(surface, (255, 220, 120), (x-3, y-2, 6, 4))
            pygame.draw.circle(surface, (255, 255, 255), (x, y), 3)
        elif self.pickup_type == "side_shield":
            # Side shield drone powerup - small flying shield icon
            pygame.draw.circle(surface, (80, 200, 255), (x, y), 9, 2)
            pygame.draw.circle(surface, (150, 230, 255), (x, y), 5)
            # small wings indicating left/right
            pygame.draw.line(surface, (100, 220, 255), (x-7, y), (x-12, y-3), 2)
            pygame.draw.line(surface, (100, 220, 255), (x+7, y), (x+12, y-3), 2)
        else:
            pygame.draw.circle(surface, self.color, (x, y), 10)
            pygame.draw.circle(surface, (255, 255, 255), (x, y), 10, 1)