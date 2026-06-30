"""Player ship with component-style state."""

from __future__ import annotations

import pygame

from game.config import COLORS, SCREEN_HEIGHT, SCREEN_WIDTH
from game.entities.entity import Damageable
from game.save.profile_data import EffectivePlayerStats


class PlayerShip(Damageable):
    def __init__(self, stats: EffectivePlayerStats) -> None:
        super().__init__(
            SCREEN_WIDTH / 2,
            SCREEN_HEIGHT - 120,
            radius=16,
            team="player",
            layer="air",
            max_hp=stats.max_hp + stats.start_health_bonus,
        )
        self.type = "player"
        self.stats = stats
        self.sprite_radius = 20
        self.color = tuple(COLORS["player"])
        self.target_pos = pygame.Vector2(self.position)
        self.smooth_factor = 8.0
        self.shield_timer = 0.0
        self.laser_timer = 0.0
        self.bomb_count = 0
        self.weapon_level_temp = 0
        self.was_hit = False
        self.magnet_radius = stats.magnet_radius
        self.fire_cooldowns: dict[str, float] = {}
        self.speed = 380 * stats.speed_modifier
        # For direct keyboard movement
        self.vx = 0.0
        self.vy = 0.0
        self.max_v = self.speed * 0.95
        self.side_shields: list[dict] = []  # [{'pos': Vector2, 'hp': int, 'ox': int}]

    def set_target(self, pos: pygame.Vector2) -> None:
        offset = pygame.Vector2(0, -40)
        self.target_pos = pos + offset
        self.target_pos.x = max(30, min(SCREEN_WIDTH - 30, self.target_pos.x))
        self.target_pos.y = max(80, min(SCREEN_HEIGHT - 60, self.target_pos.y))

    def apply_keyboard_move(self, dx: float, dy: float, dt: float) -> None:
        """Direct responsive movement from keyboard input."""
        if dx == 0 and dy == 0:
            self.vx *= 0.6
            self.vy *= 0.6
            return
        move_dir = pygame.Vector2(dx, dy)
        if move_dir.length_squared() > 0:
            move_dir.scale_to_length(1.0)
        accel = self.speed * 2.2
        self.vx = move_dir.x * accel
        self.vy = move_dir.y * accel
        # clamp to max speed
        vlen = (self.vx**2 + self.vy**2) ** 0.5
        if vlen > self.max_v:
            s = self.max_v / vlen
            self.vx *= s
            self.vy *= s

    def update(self, dt: float) -> None:
        # Support target smoothing (mouse) + direct velocity (keyboard)
        if self.vx != 0 or self.vy != 0:
            self.position.x += self.vx * dt
            self.position.y += self.vy * dt
            self.vx *= max(0.0, 1 - 7.5 * dt)  # light friction
            self.vy *= max(0.0, 1 - 7.5 * dt)
            self.target_pos = pygame.Vector2(self.position)
        else:
            diff = self.target_pos - self.position
            self.position += diff * min(1.0, self.smooth_factor * dt)
        self.position.x = max(25, min(SCREEN_WIDTH - 25, self.position.x))
        self.position.y = max(70, min(SCREEN_HEIGHT - 55, self.position.y))

        # Update side shields to follow player (smooth)
        for s in self.side_shields:
            target_x = self.position.x + s['ox']
            target_y = self.position.y + 2
            s['pos'].x += (target_x - s['pos'].x) * 0.22
            s['pos'].y += (target_y - s['pos'].y) * 0.22

        if self.shield_timer > 0:
            self.shield_timer -= dt
            self.invulnerable = self.shield_timer > 0
        if self.laser_timer > 0:
            self.laser_timer -= dt
        super().update(dt)

    def apply_damage(self, amount: float) -> bool:
        if self.shield_timer > 0:
            return False
        hit = self.take_damage(amount)
        if hit or amount > 0:
            self.was_hit = True
            self.invuln_timer = 1.2
            self.invulnerable = True
        return hit

    def heal(self, amount: float) -> None:
        self.current_hp = min(self.max_hp, self.current_hp + amount)

    def activate_shield(self, duration: float) -> None:
        self.shield_timer = duration  # refresh on collect, not infinite stack

    def activate_laser(self, duration: float) -> None:
        self.laser_timer = max(self.laser_timer, duration)

    def add_bomb(self, count: int = 1) -> None:
        self.bomb_count += count

    def activate_side_shield(self, hp: int = 25) -> None:
        """Deploy two small side shields that follow left and right of the player."""
        self.side_shields = [
            {'pos': pygame.Vector2(self.position.x - 22, self.position.y + 2), 'hp': hp, 'ox': -22},
            {'pos': pygame.Vector2(self.position.x + 22, self.position.y + 2), 'hp': hp, 'ox': 22},
        ]

    def get_power_level(self) -> int:
        """0 = base, 5 = max. Used for bullet color + visual upgrades."""
        temp = getattr(self, 'weapon_level_temp', 0)
        # Combine temp powerups + permanent hangar upgrades
        perm = 0
        if self.stats.main_damage > 18:
            perm += 1
        if self.stats.main_damage > 30:
            perm += 1
        if self.stats.wing_count > 0:
            perm += 1
        if self.stats.missile_damage > 55:
            perm += 1
        return min(5, temp + perm)

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        x, y = int(self.position.x), int(self.position.y)
        r = self.sprite_radius
        flash = self.flash_timer > 0
        body_color = (255, 255, 255) if flash else self.color
        power = self.get_power_level()
        # Power level tints the ship accents and flames
        if power >= 5:
            accent = (255, 200, 50) if not flash else (255, 230, 150)
            flame_base = (255, 180, 30)
        elif power >= 3:
            accent = (255, 90, 60) if not flash else (255, 150, 100)
            flame_base = (255, 120, 50)
        elif power >= 2:
            accent = (90, 220, 80) if not flash else (150, 255, 120)
            flame_base = (80, 220, 60)
        else:
            accent = (200, 230, 255) if flash else (40, 120, 200)
            flame_base = (40, 180, 255)

        # Shield glow
        if self.shield_timer > 0:
            pygame.draw.circle(surface, (80, 200, 255), (x, y), r + 14, 3)
            pygame.draw.circle(surface, (150, 230, 255), (x, y), r + 7, 1)

        # Main fuselage (metallic body)
        body_pts = [
            (x, y - r + 2),           # nose tip
            (x - 7, y - r + 14),
            (x - 9, y + 2),
            (x, y + 8),
            (x + 9, y + 2),
            (x + 7, y - r + 14),
        ]
        pygame.draw.polygon(surface, body_color, body_pts)
        pygame.draw.polygon(surface, (20, 40, 70), body_pts, 2)

        # Swept wings (detailed, SkyForce style)
        wing_color = (30, 90, 160) if not flash else (180, 200, 220)
        # Left wing
        lwing = [(x - 3, y - 2), (x - 18, y + 5), (x - 16, y + 12), (x - 2, y + 6)]
        pygame.draw.polygon(surface, wing_color, lwing)
        pygame.draw.polygon(surface, (10, 30, 60), lwing, 1)
        # Right wing
        rwing = [(x + 3, y - 2), (x + 18, y + 5), (x + 16, y + 12), (x + 2, y + 6)]
        pygame.draw.polygon(surface, wing_color, rwing)
        pygame.draw.polygon(surface, (10, 30, 60), rwing, 1)

        # Wing tips / guns (cool detail) - base + powered color
        gun_col = accent if power > 1 else (255, 80, 60)
        pygame.draw.circle(surface, gun_col, (x - 16, y + 7), 3)
        pygame.draw.circle(surface, gun_col, (x + 16, y + 7), 3)

        # === Visible additional weapons from hangar ===
        wing_count = getattr(self.stats, 'wing_count', 0)
        if wing_count > 0:
            # Twin side cannons - clearly visible "additional canons"
            # Extra gun barrels on wings
            for wx, sign in [(-13, -1), (13, 1)]:
                # Barrel
                pygame.draw.rect(surface, (60, 70, 90), (x + wx - 2, y + 3, 4, 8))
                pygame.draw.circle(surface, (200, 80, 40), (x + wx, y + 9), 2)
            # Second pair if higher wing level
            if wing_count > 1:
                for wx in [-19, 19]:
                    pygame.draw.rect(surface, (80, 60, 70), (x + wx - 1, y + 5, 3, 6))
                    pygame.draw.circle(surface, (255, 120, 50), (x + wx, y + 10), 2)

        # Rocket pods / seeking weapons visible
        if self.stats.missile_damage > 45:
            # Rear rocket launchers (visible upgrade)
            for rx in [-7, 7]:
                pygame.draw.rect(surface, (70, 55, 40), (x + rx - 3, y + 5, 6, 10))
                pygame.draw.circle(surface, (180, 120, 40), (x + rx, y + 13), 2)
            if self.stats.missile_damage > 70:
                # Extra rocket for higher missile upgrade
                pygame.draw.rect(surface, (90, 65, 30), (x - 2, y + 4, 4, 9))

        # Cockpit / canopy (bright highlight)
        canopy_pts = [(x - 4, y - 6), (x + 4, y - 6), (x + 3, y + 1), (x - 3, y + 1)]
        pygame.draw.polygon(surface, (100, 220, 255), canopy_pts)
        pygame.draw.polygon(surface, (255, 255, 255), [(x-2, y-5), (x+2, y-5), (x+1, y-1)], 0)

        # Engine block / rear
        eng_pts = [(x - 8, y + 6), (x + 8, y + 6), (x + 6, y + 14), (x - 6, y + 14)]
        pygame.draw.polygon(surface, (50, 60, 80), eng_pts)
        pygame.draw.polygon(surface, (20, 25, 40), eng_pts, 1)

        # Thruster nozzles (3) - more if powered
        nozzles = 3
        if wing_count > 0:
            nozzles = 5
        nozzle_xs = [-6, -2, 2, 6] if nozzles > 3 else [-5, 0, 5]
        for ox in nozzle_xs[:nozzles]:
            pygame.draw.rect(surface, (30, 35, 50), (x + ox - 3, y + 13, 6, 5), border_radius=1)

        # Dynamic engine flames / thrust - color changes with power level
        flame_len = 12 + (3 if flash else 0)
        # Outer flame
        pygame.draw.polygon(surface, flame_base, [
            (x - 4, y + 18), (x + 4, y + 18),
            (x + 2, y + 18 + flame_len), (x - 2, y + 18 + flame_len)
        ])
        # Core hot flame
        pygame.draw.polygon(surface, (255, 255, 220), [
            (x - 2, y + 17), (x + 2, y + 17),
            (x + 1, y + 17 + flame_len * 0.7), (x - 1, y + 17 + flame_len * 0.7)
        ])

        # Side shields (small flying shields left/right)
        for s in self.side_shields:
            sx, sy = int(s['pos'].x), int(s['pos'].y)
            # Outer shield glow
            pygame.draw.circle(surface, (60, 180, 255), (sx, sy), 8, 2)
            # Inner solid
            pygame.draw.circle(surface, (120, 210, 255), (sx, sy), 5)
            # Small core
            pygame.draw.circle(surface, (200, 240, 255), (sx, sy), 2)
            # Tiny hp indicator
            if s.get('hp', 0) > 0:
                hp_ratio = max(0.0, min(1.0, s['hp'] / 25))
                pygame.draw.rect(surface, (40, 80, 120), (sx - 5, sy + 7, 10, 2))
                pygame.draw.rect(surface, (100, 200, 255), (sx - 5, sy + 7, int(10 * hp_ratio), 2))

        # Laser beam visual (if active)
        if self.laser_timer > 0:
            pygame.draw.line(surface, (80, 255, 255), (x, y - r - 2), (x, y - 55), 4)
            pygame.draw.line(surface, (200, 255, 255), (x, y - r - 2), (x, y - 55), 2)

        # HP bar (sleek, game HUD style)
        bar_w = 52
        bx = x - bar_w // 2
        by = y + 20
        ratio = max(0.0, min(1.0, self.current_hp / self.max_hp))
        pygame.draw.rect(surface, (25, 35, 55), (bx, by, bar_w, 4), border_radius=1)
        if ratio > 0:
            pygame.draw.rect(surface, (80, 255, 140) if ratio > 0.3 else (255, 180, 60), (bx, by, int(bar_w * ratio), 4))
        # Extra graphic detail: small side vents
        pygame.draw.line(surface, (30, 50, 60), (x - 10, y + 2), (x - 14, y + 5), 1)
        pygame.draw.line(surface, (30, 50, 60), (x + 10, y + 2), (x + 14, y + 5), 1)