"""Base entity classes."""

from __future__ import annotations

import math
import uuid
from typing import Callable

import pygame

from game.ui.rendering import draw_glow_circle, draw_streak


class Entity:
    _id_counter = 0

    def __init__(
        self,
        x: float,
        y: float,
        radius: float = 10,
        team: str = "neutral",
        layer: str = "air",
    ) -> None:
        Entity._id_counter += 1
        self.id = f"e{Entity._id_counter}"
        self.type = "entity"
        self.position = pygame.Vector2(x, y)
        self.velocity = pygame.Vector2(0, 0)
        self.rotation = 0.0
        self.radius = radius
        self.active = True
        self.team = team
        self.layer = layer
        self.color = (200, 200, 200)
        self.flash_timer = 0.0

    def update(self, dt: float) -> None:
        self.position += self.velocity * dt
        if self.flash_timer > 0:
            self.flash_timer -= dt

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        color = (255, 255, 255) if self.flash_timer > 0 else self.color
        pygame.draw.circle(surface, color, (int(self.position.x), int(self.position.y)), int(self.radius))

    def distance_to(self, other: Entity) -> float:
        return self.position.distance_to(other.position)

    def collides_with(self, other: Entity) -> bool:
        return self.distance_to(other) < (self.radius + other.radius)


class Damageable(Entity):
    def __init__(self, *args, max_hp: float = 100, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.max_hp = max_hp
        self.current_hp = max_hp
        self.armor = 0
        self.invulnerable = False
        self.invuln_timer = 0.0
        self.damage_resistance = 0.0
        self.on_destroy_callbacks: list[Callable] = []

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.invuln_timer > 0:
            self.invuln_timer -= dt
            self.invulnerable = self.invuln_timer > 0

    def take_damage(self, amount: float) -> bool:
        if not self.active or self.invulnerable:
            return False
        actual = max(1, amount - self.armor) * (1 - self.damage_resistance)
        self.current_hp -= actual
        self.flash_timer = 0.08
        if self.current_hp <= 0:
            self.destroy()
            return True
        return False

    def destroy(self) -> None:
        if not self.active:
            return
        self.active = False
        for cb in self.on_destroy_callbacks:
            cb(self)

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        super().draw(surface)
        if self.max_hp > 0 and self.type != "player":
            bar_w = self.radius * 2
            ratio = max(0, self.current_hp / self.max_hp)
            bx = int(self.position.x - self.radius)
            by = int(self.position.y - self.radius - 8)
            pygame.draw.rect(surface, (40, 40, 60), (bx, by, bar_w, 4))
            pygame.draw.rect(surface, (80, 220, 120), (bx, by, int(bar_w * ratio), 4))


class Projectile(Entity):
    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        damage: float,
        projectile_type: str,
        team: str,
        radius: float = 4,
        homing: bool = False,
        lifetime: float = 5.0,
    ) -> None:
        super().__init__(x, y, radius=radius, team=team, layer="projectile")
        self.type = "projectile"
        self.velocity = pygame.Vector2(vx, vy)
        self.damage = damage
        self.projectile_type = projectile_type
        self.homing = homing
        self.lifetime = lifetime
        self.age = 0.0
        self.homing_target: Entity | None = None

    def update(self, dt: float) -> None:
        if self.homing and self.homing_target and self.homing_target.active:
            direction = self.homing_target.position - self.position
            if direction.length_squared() > 1:
                direction = direction.normalize()
                speed = self.velocity.length()
                self.velocity = direction * speed
        super().update(dt)
        self.age += dt
        if self.age >= self.lifetime:
            self.active = False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        px, py = int(self.position.x), int(self.position.y)
        r = int(max(2, self.radius))
        c = self.color
        # SkyForce-style: streaks + glow for player bullets, hot dots for enemy
        if self.team == "player":
            # Dynamic power colors with special effects
            glow = (min(255, c[0] + 90), min(255, c[1] + 90), min(255, 255))
            tail = max(9, int(abs(self.velocity.y) * 0.035))
            draw_streak(surface, glow, (px, py + tail), (px, py - 4), max(2, r), 150)
            draw_glow_circle(surface, glow, (px, py), r + 3, 90, 2)
            pygame.draw.circle(surface, c, (px, py), r)
            pygame.draw.circle(surface, (255, 255, 245), (px, py - 1), max(1, r - 2))
            # Extra gold sparkle for max power
            if c[0] > 240 and c[1] > 180:  # looks like gold
                pygame.draw.circle(surface, (255, 255, 220), (px, py - 2), 1)
                pygame.draw.circle(surface, (255, 255, 150), (px + 1, py + 1), 1)
            # Special rocket visual for missiles
            if "missile" in (getattr(self, "projectile_type", "") or ""):
                # Fins
                pygame.draw.polygon(surface, (200, 160, 60), [(px-3, py+1), (px+3, py+1), (px, py+5)])
                pygame.draw.line(surface, (255, 255, 180), (px, py-2), (px, py+3), 1)
        else:
            # Enemy shots: hotter core, different for variety
            if r > 6:  # large ones like boss
                draw_glow_circle(surface, c, (px, py), r + 5, 85, 2)
                pygame.draw.circle(surface, (255, 100, 50), (px, py), r + 3)
                pygame.draw.circle(surface, c, (px, py), r)
                pygame.draw.circle(surface, (255, 200, 100), (px, py), r - 3)
            else:
                draw_glow_circle(surface, c, (px, py), r + 3, 75, 2)
                pygame.draw.circle(surface, (255, 180, 100), (px, py), r + 2)
                pygame.draw.circle(surface, c, (px, py), r)
                pygame.draw.circle(surface, (255, 255, 220), (px, py), max(1, r - 2))
