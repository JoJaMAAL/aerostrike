"""Boss with phase state machine."""

from __future__ import annotations

import math

import pygame

from game.config import SCREEN_WIDTH
from game.entities.entity import Damageable


class Boss(Damageable):
    def __init__(self, definition: dict, x: float, y: float) -> None:
        super().__init__(
            x,
            y,
            radius=definition.get("radius", 50),
            team="enemy",
            layer="air",
            max_hp=definition["max_hp"],
        )
        self.type = "boss"
        self.boss_id = definition["boss_id"]
        self.name = definition.get("name", "Boss")
        self.phases = definition.get("phases", [])
        self.current_phase = 0
        self.drop_table = definition.get("drop_table", "boss_default")
        self.collision_damage = definition.get("collision_damage", 50)
        self.fire_cooldown = 0.0
        self.color = (180, 60, 200)
        self.entered = False
        self.target_y = y
        self.entry_speed = 95  # faster entry so boss becomes visible quicker
        self.rotor_angle = 0.0
        self.rotor_speed = 14.0  # fast spinning blades
        self.base_x = x
        self.sway_timer = 0.0
        self.move_amp = 75
        self.move_speed = 1.1

    @property
    def hp_ratio(self) -> float:
        return self.current_hp / self.max_hp if self.max_hp > 0 else 0

    def update_phase(self) -> dict:
        for i, phase in enumerate(self.phases):
            if self.hp_ratio <= phase["hp_threshold"] and self.hp_ratio > 0:
                self.current_phase = i
                return phase
        return self.phases[-1] if self.phases else {}

    def update(self, dt: float, player=None) -> None:
        if not self.entered:
            if self.position.y > self.target_y:
                self.position.y -= self.entry_speed * dt
            else:
                self.entered = True
                self.base_x = self.position.x
        self.update_phase()
        if self.fire_cooldown > 0:
            self.fire_cooldown -= dt
        self.rotor_angle += self.rotor_speed * dt

        # Dynamic boss movement - actively moves, chases player, visible
        if self.entered:
            self.sway_timer += dt
            is_final = "final" in self.boss_id.lower() or "colossus" in self.boss_id.lower() or "leviathan" in self.boss_id.lower() or "overlord" in self.boss_id.lower()
            # Stronger horizontal chase toward player, even more for final bosses
            target_x = self.base_x
            chase_mult = 0.45 if is_final else 0.3
            if player and player.active:
                chase = (player.position.x - self.position.x) * chase_mult
                target_x = self.position.x + chase
            # Add pronounced sway, bigger for end bosses
            amp_mult = 1.5 if is_final else 1.2
            amp = self.move_amp * (amp_mult + (1.0 - self.hp_ratio) * 0.8)
            target_x += math.sin(self.sway_timer * self.move_speed) * amp
            dx = (target_x - self.position.x) * (3.2 if is_final else 2.8) * dt
            self.position.x += dx
            self.position.x = max(55, min(SCREEN_WIDTH - 55, self.position.x))

            # Vertical bobbing to stay visible and threatening (not too high)
            bob = math.sin(self.sway_timer * 0.7) * (25 if is_final else 18)
            target_y = (80 if is_final else 95) + bob
            dy = (target_y - self.position.y) * (1.2 if is_final else 1.0) * dt
            self.position.y += dy
            max_y = 320 if is_final else 280
            self.position.y = max(50 if is_final else 60, min(max_y, self.position.y))

        super().update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        x, y = int(self.position.x), int(self.position.y)
        r = int(self.radius)
        color = (255, 200, 255) if self.flash_timer > 0 else self.color

        # === Unique boss designs per level for medium and final bosses ===
        bid = self.boss_id.lower()

        if "coastal" in bid or "helo" in bid:
            # Coastal mid/final - patrol helicopter gunship
            hull = (45, 48, 55)
            accent = color
            dark = (22, 24, 28)
            pygame.draw.ellipse(surface, hull, (x - r + 8, y - 12, int(r * 1.7), 32))
            pygame.draw.ellipse(surface, dark, (x - r + 14, y - 6, int(r * 1.4), 18))
            pygame.draw.polygon(surface, hull, [(x - r + 10, y + 2), (x - r - 4, y + 6), (x - r + 10, y + 10)])
            pygame.draw.ellipse(surface, (90, 170, 210), (x - r + 22, y - 3, 18, 12))
            # Spinning rotor
            cx, cy = x, y - 14
            blade_len = r * 0.9
            for i in range(4):
                ang = self.rotor_angle + (i * math.pi / 2)
                bx = cx + math.cos(ang) * blade_len
                by = cy + math.sin(ang) * (blade_len * 0.4)
                pygame.draw.line(surface, (70, 75, 82), (cx, cy), (bx, by), 4)
            pygame.draw.circle(surface, (255, 200, 80), (cx, cy), 4)

        elif "city" in bid:
            # City mid/final - urban assault drone carrier
            hull = (50, 48, 55)
            accent = color
            dark = (25, 23, 28)
            pygame.draw.ellipse(surface, hull, (x - r, y - 8, r * 2, 22))
            pygame.draw.rect(surface, dark, (x - r//2, y - 12, r, 8))
            # Swept wings with gun pods
            pygame.draw.polygon(surface, accent, [(x - 10, y), (x - r - 5, y - 15), (x - 5, y + 5)])
            pygame.draw.polygon(surface, accent, [(x + 10, y), (x + r + 5, y - 15), (x + 5, y + 5)])
            for tx in (-r//3, r//3):
                pygame.draw.circle(surface, (255, 100, 50), (x + tx, y + 4), 4)

        elif "space" in bid:
            # Space mid/final - sleek alien tech ship
            hull = (30, 35, 50)
            accent = (180, 200, 255)
            pygame.draw.ellipse(surface, hull, (x - r, y - 10, r*2, 20))
            pygame.draw.polygon(surface, accent, [(x - r + 5, y), (x - 5, y - 18), (x + 5, y - 18), (x + r - 5, y)])
            # Glowing core and thrusters
            pygame.draw.circle(surface, (100, 255, 255), (x, y - 2), 5)
            for ex in (-8, 8):
                pygame.draw.ellipse(surface, (80, 180, 255), (x + ex - 4, y + 6, 8, 10))

        elif "water" in bid:
            # Water mid/final - aquatic armored sub-ship
            hull = (20, 50, 70)
            accent = color
            pygame.draw.ellipse(surface, hull, (x - r + 5, y - 8, r * 1.6, 18))
            pygame.draw.polygon(surface, accent, [(x - r + 8, y + 2), (x - r - 5, y + 10), (x - 10, y + 2)])
            # Fin and bubbles
            pygame.draw.ellipse(surface, (60, 120, 150), (x + r - 15, y - 4, 12, 8))
            for bx in range(-2, 3):
                pygame.draw.circle(surface, (150, 220, 255), (x + bx * 4, y + 8), 2)

        elif "asteroid" in bid:
            # Asteroid mid/final - rugged mining rig ship
            hull = (60, 55, 45)
            accent = color
            pygame.draw.polygon(surface, hull, [(x, y - 12), (x - r, y + 8), (x + r, y + 8)])
            pygame.draw.rect(surface, (40, 35, 30), (x - 8, y - 5, 16, 10))
            # Drill bits and rock details
            for dx in (-10, 10):
                pygame.draw.line(surface, accent, (x + dx, y + 5), (x + dx, y + 14), 3)

        elif "sun" in bid:
            # Sun mid/final - fiery plasma armed cruiser
            hull = (70, 30, 10)
            accent = (255, 180, 50)
            pygame.draw.ellipse(surface, hull, (x - r, y - 6, r*2, 16))
            pygame.draw.ellipse(surface, accent, (x - r//2, y - 10, r, 8))
            # Flame exhausts that "pulse"
            for ex in (-6, 6):
                pygame.draw.polygon(surface, (255, 120, 20), [(x + ex - 3, y + 6), (x + ex + 3, y + 6), (x + ex, y + 18)])

        elif "gun" in bid:
            # Gun mid/final - massive weapons platform
            hull = (40, 42, 48)
            accent = color
            pygame.draw.rect(surface, hull, (x - r, y - 5, r*2, 14))
            pygame.draw.rect(surface, (25, 25, 30), (x - r + 5, y - 10, r - 10, 6))
            # Multiple gun turrets
            for gx in (-r//2, 0, r//2):
                pygame.draw.circle(surface, accent, (x + gx, y + 2), 5)
                pygame.draw.line(surface, (255, 80, 30), (x + gx, y + 2), (x + gx, y + 12), 2)

        else:
            # Fallback simple ship
            pygame.draw.ellipse(surface, (50, 48, 55), (x - r, y - 10, r * 2 + 10, 26))
            pygame.draw.ellipse(surface, (25, 23, 28), (x - r + 6, y - 4, r * 1.6, 14))

        # Common small HP bar for all bosses
        if self.max_hp > 0:
            bar_w = int(r * 1.55)
            bx = x - bar_w // 2
            by = y - r - 8
            ratio = max(0.0, min(1.0, self.current_hp / self.max_hp))
            pygame.draw.rect(surface, (20, 18, 26), (bx, by, bar_w, 4))
            pygame.draw.rect(surface, (255, 110, 200), (bx, by, int(bar_w * ratio), 4))