"""Enemy entities."""

from __future__ import annotations

import math
import random

import pygame

from game.core.data_loader import DataLoader
from game.entities.entity import Damageable


class Enemy(Damageable):
    def __init__(
        self,
        enemy_id: str,
        x: float,
        y: float,
        path_id: str,
        loader: DataLoader,
        difficulty_mult: float = 1.0,
    ) -> None:
        defn = loader.get_enemy(enemy_id)
        super().__init__(
            x,
            y,
            radius=defn["radius"],
            team="enemy",
            layer=defn.get("layer", "air"),
            max_hp=defn["hp"] * difficulty_mult,
        )
        self.type = "enemy"
        self.enemy_id = enemy_id
        self.defn = defn
        self.path_id = path_id
        self.path = loader.get_path(path_id)
        self.path_time = 0.0
        self.spawn_x = x
        self.fire_cooldown = random.uniform(0.3, 1.0)
        self.color = tuple(defn.get("color", [255, 90, 70]))
        self.counts_for_medal = defn.get("counts_for_100_percent", True)
        self.collision_damage = defn["collision_damage"]
        self.score = defn["score"]
        self.drop_table = defn["drop_table"]
        self.weapon_pattern = defn.get("weapon_pattern")
        base_speed = defn.get("speed", 60)
        self.theme = "coast"  # set by level_controller for visual variety

        if self.path["type"] == "stationary":
            self.ground_y = self.path.get("ground_y", 680)
            self.position.y = self.ground_y
            self.velocity = pygame.Vector2(0, 0)
        else:
            self.velocity = pygame.Vector2(0, base_speed)

    def update(self, dt: float, player=None) -> None:
        self.path_time += dt
        path_type = self.path["type"]

        if self.enemy_id == "kamikaze" and player and player.active:
            # Kamikaze: aggressively home toward player
            direction = player.position - self.position
            if direction.length_squared() > 1:
                speed = self.defn.get("speed", 140) * 1.6
                self.velocity = direction.normalize() * speed
        else:
            if path_type == "linear":
                self.velocity = pygame.Vector2(0, self.defn.get("speed", 60))
            elif path_type == "sine":
                amp = self.path.get("amplitude", 60)
                freq = self.path.get("frequency", 1.5)
                phase = self.path.get("phase", 0)
                vy = self.defn.get("speed", 60) * self.path.get("vy", 1)
                self.position.x = self.spawn_x + math.sin(self.path_time * freq + phase) * amp
                self.velocity = pygame.Vector2(0, vy)
            elif path_type == "dive":
                if self.path_time < 1.5:
                    self.velocity = pygame.Vector2(0, self.path.get("dive_speed", 180))
                else:
                    self.velocity = pygame.Vector2(0, -120)
            elif path_type == "stationary":
                self.velocity = pygame.Vector2(0, 0)
            else:
                self.velocity = pygame.Vector2(0, self.defn.get("speed", 60))

        super().update(dt)
        if self.position.y > 900 or self.position.y < -100:
            self.active = False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        x, y = int(self.position.x), int(self.position.y)
        base = (255, 255, 255) if self.flash_timer > 0 else self.color
        eid = self.enemy_id

        # Enemy palette: use the enemy color for distinct look per type
        # Darken the base color for hull
        r, g, b = base
        hull = (max(20, r//2), max(20, g//2), max(20, b//2))
        accent = base
        engine_glow = (255, 120, 40)

        # Theme variation for different levels
        if getattr(self, "theme", "coast") == "city":
            engine_glow = (255, 90, 50)
            accent = (min(255, r+20), max(20, g-10), min(255, b+10))
        else:
            # coastal - slightly more teal/cyan enemy energy
            engine_glow = (255, 140, 60)
            accent = (min(255, r+10), min(255, g+10), min(255, b+30))

        if self.layer == "ground":
            # Anti-air turret emplacement - heavily armored ground defense with rotating barrel look
            pygame.draw.rect(surface, hull, (x - 16, y - 6, 32, 16), border_radius=2)
            pygame.draw.rect(surface, (35, 28, 22), (x - 8, y - 12, 16, 6))
            # Base with treads for ground distinction
            pygame.draw.rect(surface, (50, 45, 35), (x - 18, y + 6, 36, 5))
            pygame.draw.rect(surface, accent, (x - 3, y - 22, 6, 11))
            pygame.draw.circle(surface, (220, 90, 30), (x, y - 23), 5)
            # Dual barrels
            pygame.draw.rect(surface, (60, 60, 55), (x - 4, y - 28, 3, 8))
            pygame.draw.rect(surface, (60, 60, 55), (x + 1, y - 28, 3, 8))
            pygame.draw.circle(surface, engine_glow, (x - 7, y + 2), 3)
            pygame.draw.circle(surface, engine_glow, (x + 7, y + 2), 3)
        elif eid == "scout":
            # Fast enemy interceptor - very sleek, small agile fighter with afterburners
            pts = [(x, y + 14), (x - 7, y - 1), (x - 5, y - 10), (x + 5, y - 10), (x + 7, y - 1)]
            pygame.draw.polygon(surface, hull, pts)
            pygame.draw.polygon(surface, (20, 18, 22), pts, 1)
            # Sharp wings + extra fins for differentiation
            pygame.draw.polygon(surface, accent, [(x-7, y-2), (x-17, y+5), (x-6, y+7)])
            pygame.draw.polygon(surface, accent, [(x+7, y-2), (x+17, y+5), (x+6, y+7)])
            pygame.draw.polygon(surface, (accent[0]//2, accent[1]//2, accent[2]//2), [(x-4, y-4), (x-10, y+2), (x-3, y+3)])
            pygame.draw.polygon(surface, (accent[0]//2, accent[1]//2, accent[2]//2), [(x+4, y-4), (x+10, y+2), (x+3, y+3)])
            # Cockpit
            pygame.draw.ellipse(surface, (200, 80, 80), (x - 3, y - 7, 6, 5))
            # Dual rear engines with glow
            pygame.draw.rect(surface, (40, 35, 38), (x - 6, y + 7, 4, 7))
            pygame.draw.rect(surface, (40, 35, 38), (x + 2, y + 7, 4, 7))
            pygame.draw.circle(surface, engine_glow, (x - 4, y + 12), 3)
            pygame.draw.circle(surface, (255, 200, 100), (x - 4, y + 12), 1)
            pygame.draw.circle(surface, engine_glow, (x + 4, y + 12), 3)
            pygame.draw.circle(surface, (255, 200, 100), (x + 4, y + 12), 1)
            # Small side thrusters for speed look
            pygame.draw.circle(surface, accent, (x - 9, y + 1), 2)
            pygame.draw.circle(surface, accent, (x + 9, y + 1), 2)
        elif eid == "fighter":
            # Standard enemy fighter - balanced, distinctive swept wings with side guns
            body = [(x, y + 15), (x - 9, y + 2), (x - 10, y - 7), (x + 10, y - 7), (x + 9, y + 2)]
            pygame.draw.polygon(surface, hull, body)
            pygame.draw.polygon(surface, (18, 16, 20), body, 2)
            # Big swept wings + visible side armaments
            pygame.draw.polygon(surface, accent, [(x-10, y-1), (x-21, y+7), (x-8, y+9), (x-5, y+2)])
            pygame.draw.polygon(surface, accent, [(x+10, y-1), (x+21, y+7), (x+8, y+9), (x+5, y+2)])
            # Extra gun pods on wings for differentiation
            pygame.draw.rect(surface, accent, (x-20, y+4, 5, 3))
            pygame.draw.rect(surface, accent, (x+15, y+4, 5, 3))
            # Canopy
            pygame.draw.ellipse(surface, (180, 70, 70), (x - 4, y - 6, 8, 5))
            # Twin engine nozzles + glow
            pygame.draw.ellipse(surface, (30, 28, 32), (x - 8, y + 8, 5, 8))
            pygame.draw.ellipse(surface, (30, 28, 32), (x + 3, y + 8, 5, 8))
            pygame.draw.circle(surface, engine_glow, (x - 5, y + 13), 4)
            pygame.draw.circle(surface, engine_glow, (x + 6, y + 13), 4)
            # Panel lines for detail
            pygame.draw.line(surface, (120, 50, 40), (x-12, y+3), (x+12, y+3), 1)
            pygame.draw.line(surface, (120, 50, 40), (x-5, y-2), (x+5, y-2), 1)
        elif eid == "bomber":
            # Heavy enemy bomber - massive, wide armored ship with lots of engines and bomb bays
            body = [(x, y + 16), (x - 13, y + 1), (x - 12, y - 8), (x + 12, y - 8), (x + 13, y + 1)]
            pygame.draw.polygon(surface, hull, body)
            pygame.draw.polygon(surface, (15, 14, 18), body, 2)
            # Thick armor plating + bomb bay
            pygame.draw.rect(surface, (70, 55, 50), (x - 9, y - 3, 18, 6), border_radius=1)
            pygame.draw.rect(surface, (50, 40, 30), (x - 6, y + 1, 12, 4))
            # Large distinctive wings with extra thrusters
            pygame.draw.polygon(surface, accent, [(x-12, y+1), (x-26, y+8), (x-10, y+10)])
            pygame.draw.polygon(surface, accent, [(x+12, y+1), (x+26, y+8), (x+10, y+10)])
            # 4 engine cluster + extra side engines
            for ox in (-9, -3, 3, 9):
                pygame.draw.ellipse(surface, (35, 30, 28), (x + ox - 3, y + 6, 6, 9))
                pygame.draw.circle(surface, engine_glow, (x + ox, y + 12), 3)
            pygame.draw.ellipse(surface, (35, 30, 28), (x - 14, y + 3, 5, 6))
            pygame.draw.ellipse(surface, (35, 30, 28), (x + 9, y + 3, 5, 6))
            # Nose guns + bomb racks
            pygame.draw.rect(surface, (90, 60, 45), (x - 2, y - 9, 4, 5))
            pygame.draw.line(surface, accent, (x-8, y+2), (x-8, y+8), 1)
            pygame.draw.line(surface, accent, (x+8, y+2), (x+8, y+8), 1)
        elif eid == "kamikaze":
            # Kamikaze: aggressive red suicide ship, pointed, flames, spikes - very distinctive
            pts = [(x, y + 16), (x - 9, y + 2), (x - 5, y - 8), (x + 5, y - 8), (x + 9, y + 2)]
            pygame.draw.polygon(surface, (200, 30, 20), pts)
            pygame.draw.polygon(surface, (80, 10, 10), pts, 2)
            # Nose spike with warning stripes
            pygame.draw.polygon(surface, (255, 200, 50), [(x, y - 9), (x - 4, y - 2), (x + 4, y - 2)])
            pygame.draw.line(surface, (255, 255, 255), (x-2, y-7), (x+2, y-7), 1)
            # Side spikes + extra aggressive fins
            pygame.draw.line(surface, (255, 80, 40), (x-8, y+3), (x-14, y-2), 2)
            pygame.draw.line(surface, (255, 80, 40), (x+8, y+3), (x+14, y-2), 2)
            pygame.draw.polygon(surface, (255, 100, 50), [(x-6, y+1), (x-12, y+6), (x-5, y+4)])
            pygame.draw.polygon(surface, (255, 100, 50), [(x+6, y+1), (x+12, y+6), (x+5, y+4)])
            # Rear thruster flames (bright and large)
            pygame.draw.polygon(surface, (255, 180, 30), [(x-5, y+8), (x+5, y+8), (x+4, y+20), (x-4, y+20)])
            pygame.draw.polygon(surface, (255, 255, 150), [(x-2, y+9), (x+2, y+9), (x+2, y+16), (x-2, y+16)])
            # Pulsing danger glow
            pygame.draw.circle(surface, (255, 50, 50), (x, y), 8, 1)
        elif eid == "interceptor":
            # Interceptor: slim fast ship, blue tones, sharp profile
            pts = [(x, y + 12), (x - 6, y), (x - 4, y - 9), (x + 4, y - 9), (x + 6, y)]
            pygame.draw.polygon(surface, hull, pts)
            pygame.draw.polygon(surface, (20, 30, 40), pts, 1)
            # Thin wings
            pygame.draw.polygon(surface, accent, [(x-6, y-1), (x-14, y+4), (x-5, y+5)])
            pygame.draw.polygon(surface, accent, [(x+6, y-1), (x+14, y+4), (x+5, y+5)])
            pygame.draw.ellipse(surface, (150, 220, 255), (x - 2, y - 5, 4, 4))
            # Boosters
            pygame.draw.rect(surface, (30, 50, 70), (x - 4, y + 6, 3, 6))
            pygame.draw.rect(surface, (30, 50, 70), (x + 1, y + 6, 3, 6))
            pygame.draw.circle(surface, (100, 200, 255), (x - 2, y + 11), 2)
            pygame.draw.circle(surface, (100, 200, 255), (x + 2, y + 11), 2)
        elif eid == "destroyer":
            # Destroyer: bulky heavy ship, dark, multiple turrets
            body = [(x, y + 18), (x - 14, y), (x - 12, y - 6), (x + 12, y - 6), (x + 14, y)]
            pygame.draw.polygon(surface, hull, body)
            pygame.draw.polygon(surface, (25, 25, 35), body, 2)
            # Armor
            pygame.draw.rect(surface, (60, 60, 80), (x - 10, y - 2, 20, 8))
            # Multiple guns
            pygame.draw.rect(surface, accent, (x - 8, y - 10, 3, 6))
            pygame.draw.rect(surface, accent, (x - 2, y - 12, 4, 8))
            pygame.draw.rect(surface, accent, (x + 5, y - 10, 3, 6))
            # Engines
            for ox in (-8, 0, 8):
                pygame.draw.ellipse(surface, (40, 40, 50), (x + ox - 4, y + 8, 8, 10))
                pygame.draw.circle(surface, engine_glow, (x + ox, y + 14), 3)
        elif eid == "assault":
            # Assault: aggressive orange, forward heavy guns
            pts = [(x, y + 15), (x - 8, y + 2), (x - 6, y - 6), (x + 6, y - 6), (x + 8, y + 2)]
            pygame.draw.polygon(surface, hull, pts)
            pygame.draw.polygon(surface, (30, 20, 10), pts, 1)
            # Big front guns
            pygame.draw.rect(surface, accent, (x - 5, y - 8, 3, 8))
            pygame.draw.rect(surface, accent, (x + 2, y - 8, 3, 8))
            pygame.draw.ellipse(surface, (255, 180, 80), (x - 6, y - 12, 4, 5))
            pygame.draw.ellipse(surface, (255, 180, 80), (x + 2, y - 12, 4, 5))
            # Wings
            pygame.draw.polygon(surface, accent, [(x-8, y+1), (x-16, y+6), (x-7, y+7)])
            pygame.draw.polygon(surface, accent, [(x+8, y+1), (x+16, y+6), (x+7, y+7)])
            # Engines
            pygame.draw.ellipse(surface, (40, 30, 20), (x - 5, y + 7, 4, 7))
            pygame.draw.ellipse(surface, (40, 30, 20), (x + 1, y + 7, 4, 7))
            pygame.draw.circle(surface, engine_glow, (x - 3, y + 12), 2)
            pygame.draw.circle(surface, engine_glow, (x + 3, y + 12), 2)
        else:
            # Fallback enemy ship
            pts = [(x, y + 13), (x - 8, y + 1), (x - 6, y - 8), (x + 6, y - 8), (x + 8, y + 1)]
            pygame.draw.polygon(surface, hull, pts)
            pygame.draw.polygon(surface, (20, 18, 22), pts, 1)
            pygame.draw.ellipse(surface, accent, (x - 3, y - 5, 6, 4))
            pygame.draw.circle(surface, engine_glow, (x - 4, y + 10), 2)
            pygame.draw.circle(surface, engine_glow, (x + 4, y + 10), 2)

        # Small enemy thruster accents (cyan-ish enemy energy on some)
        if self.layer != "ground":
            pygame.draw.circle(surface, (255, 80, 30), (x - 3, y + 9), 1)
            pygame.draw.circle(surface, (255, 80, 30), (x + 3, y + 9), 1)

        # Slim HP bar (red enemy style)
        if self.max_hp > 0:
            bar_w = int(self.radius * 1.7)
            bx = x - bar_w // 2
            by = y - int(self.radius) - 8
            ratio = max(0.0, min(1.0, self.current_hp / self.max_hp))
            pygame.draw.rect(surface, (25, 22, 28), (bx, by, bar_w, 3))
            pygame.draw.rect(surface, (255, 85, 65), (bx, by, int(bar_w * ratio), 3))