"""Level timeline: waves, rescue, pickups, boss."""

from __future__ import annotations

import random

from game.config import DIFFICULTY_PROFILES, SCREEN_WIDTH
from game.core.data_loader import DataLoader
from game.core.event_bus import EventBus
from game.entities.boss import Boss
from game.entities.enemy import Enemy
from game.entities.pickup import Pickup
from game.entities.survivor import Survivor
from game.systems.background_system import ThemedBackground


class LevelController:
    def __init__(
        self,
        stage_id: str,
        difficulty: str,
        loader: DataLoader,
        events: EventBus,
        objective,
        pickup_system,
        rescue_system,
    ) -> None:
        self.stage = loader.load_level(stage_id)
        self.difficulty = difficulty
        self.loader = loader
        self.events = events
        self.objective = objective
        self.pickup_system = pickup_system
        self.rescue_system = rescue_system
        self.diff_mult = DIFFICULTY_PROFILES.get(difficulty, DIFFICULTY_PROFILES["normal"])
        self.background = ThemedBackground(self.stage)

        self.elapsed = 0.0
        self.scroll_speed = self.stage["base_scroll_speed"]
        self.enemies: list[Enemy] = []
        self.boss: Boss | None = None
        self.wave_index = 0
        self.rescue_index = 0
        self.pickup_index = 0
        self.boss_spawned = False
        self.mid_boss_spawned = False
        self.level_complete = False
        self.star_pickups_spawned = 0
        self.mid_boss: Boss | None = None

        self._scheduled_waves = sorted(self.stage.get("waves", []), key=lambda w: w["time"])
        self._scheduled_rescues = sorted(self.stage.get("rescue_events", []), key=lambda r: r["time"])
        self._scheduled_pickups = sorted(self.stage.get("pickup_events", []), key=lambda p: p["time"])

        placed = self.stage.get("star_pickups_placed", 0)
        self.objective.register_star_spawn(placed)
        for _ in range(placed):
            self._spawn_ambient_star()

    def _spawn_ambient_star(self) -> None:
        x = random.randint(40, int(SCREEN_WIDTH) - 40)
        self.pickup_system.add_pickup(Pickup("stars", x, -20, random.randint(1, 2)))
        self.star_pickups_spawned += 1

    def _formation_positions(self, formation: str, count: int, x_start: float) -> list[float]:
        if formation == "line":
            spacing = 50
            start = x_start - (count - 1) * spacing / 2
            return [start + i * spacing for i in range(count)]
        if formation == "v_shape":
            return [x_start + (i - count // 2) * 40 for i in range(count)]
        return [random.randint(50, int(SCREEN_WIDTH) - 50) for _ in range(count)]

    def update(self, dt: float, player=None) -> None:
        if self.level_complete:
            return
        self.elapsed += dt

        while self.wave_index < len(self._scheduled_waves):
            wave = self._scheduled_waves[self.wave_index]
            if self.elapsed < wave["time"]:
                break
            positions = self._formation_positions(
                wave.get("formation", "line"),
                wave["count"],
                wave.get("x_start", SCREEN_WIDTH / 2),
            )
            density = self.diff_mult.get("spawn_density", 1.0)
            extra = int(wave["count"] * (density - 1))
            for x in positions:
                enemy = Enemy(
                    wave["enemy_type"],
                    x,
                    -30,
                    wave.get("path", "straight_down"),
                    self.loader,
                    self.diff_mult["hp"],
                )
                enemy.theme = self.stage.get("theme", "coast")
                self.enemies.append(enemy)
                self.objective.register_enemy_spawn(enemy.counts_for_medal)
            for _ in range(extra):
                x = random.randint(50, int(SCREEN_WIDTH) - 50)
                enemy = Enemy(
                    wave["enemy_type"],
                    x,
                    -50,
                    wave.get("path", "straight_down"),
                    self.loader,
                    self.diff_mult["hp"],
                )
                enemy.theme = self.stage.get("theme", "coast")
                self.enemies.append(enemy)
                self.objective.register_enemy_spawn(enemy.counts_for_medal)
            self.wave_index += 1

        while self.rescue_index < len(self._scheduled_rescues):
            evt = self._scheduled_rescues[self.rescue_index]
            if self.elapsed < evt["time"]:
                break
            pos = evt["position"]
            survivor = Survivor(
                pos[0],
                pos[1],
                evt.get("required_hover_time", 1.5),
                evt.get("zone_radius", 55),
                evt.get("reward_stars", 5),
            )
            self.rescue_system.add_survivor(survivor)
            self.objective.register_human_spawn()
            self.rescue_index += 1

        while self.pickup_index < len(self._scheduled_pickups):
            evt = self._scheduled_pickups[self.pickup_index]
            if self.elapsed < evt["time"]:
                break
            pos = evt["position"]
            self.pickup_system.add_pickup(Pickup(evt["type"], pos[0], pos[1], evt.get("value", 1)))
            if evt["type"] == "stars":
                self.objective.register_star_spawn(evt.get("value", 1))
            self.pickup_index += 1

        boss_def = self.stage.get("boss")
        if boss_def and not self.boss_spawned and self.elapsed >= boss_def["spawn_time"]:
            self.boss_spawned = True
            hp = boss_def["max_hp"] * self.diff_mult["hp"]
            boss_def = {**boss_def, "max_hp": hp}
            self.boss = Boss(boss_def, SCREEN_WIDTH / 2, -80)
            self.boss.target_y = 95  # lower so player can see the boss clearly
            self.objective.register_enemy_spawn(True)

        # Medium boss in the middle of the level
        mid_boss_def = self.stage.get("mid_boss")
        if mid_boss_def and not self.mid_boss_spawned and self.elapsed >= mid_boss_def["spawn_time"]:
            self.mid_boss_spawned = True
            hp = mid_boss_def["max_hp"] * self.diff_mult["hp"]
            mid_boss_def = {**mid_boss_def, "max_hp": hp}
            self.mid_boss = Boss(mid_boss_def, SCREEN_WIDTH / 2, -80)
            self.mid_boss.target_y = 120
            self.objective.register_enemy_spawn(True)

        for enemy in self.enemies:
            enemy.update(dt, player)
        self.enemies = [e for e in self.enemies if e.active]

        if self.boss:
            self.boss.update(dt, player)

        if self.mid_boss:
            self.mid_boss.update(dt, player)

        duration = self.stage.get("duration", 90)
        if self.boss and not self.boss.active:
            self.level_complete = True
            self.objective.stage_complete = True
        elif not boss_def and self.elapsed >= duration:
            self.level_complete = True
            self.objective.stage_complete = True

    def draw_background(self, surface, offset_y: float) -> None:
        self.background.draw(surface, offset_y)
        return
        color = tuple(self.stage.get("background_color", [20, 40, 70]))
        theme = self.stage.get("theme", "coast")
        w, h = surface.get_size()
        import pygame
        import math
        import random

        # Sky gradient - different saturation per theme
        for yy in range(h):
            t = yy / h
            r = int(color[0] * (0.55 + 0.45 * t))
            g = int(color[1] * (0.55 + 0.45 * t))
            b = int(color[2] * (0.6 + 0.4 * t))
            pygame.draw.line(surface, (r, g, b), (0, yy), (w, yy))

        # Stars and moving lights base
        star_col = (140, 160, 210) if theme == "city" else (190, 210, 240)
        star_off = offset_y * 0.18
        n_stars = 22 if theme == "city" else 32
        for i in range(n_stars):
            sx = (41 * i + 11) % w
            sy = int((i * 31 + star_off * (0.5 if theme == "city" else 0.7)) % (h * 0.68))
            sz = 1 if (i % 4 != 1) else 2
            pygame.draw.circle(surface, star_col, (sx, sy), sz)

        # Mid atmospheric / haze lines
        grid_off = int(offset_y * 0.6) % 42
        for yy in range(-30, h + 50, 42):
            y = (yy + grid_off) % h
            shade = tuple(min(255, c + (18 if theme == "city" else 26)) for c in color)
            pygame.draw.line(surface, shade, (0, y), (w, y), 1)

        ground_y = int(h * (0.58 if theme == "city" else 0.64))

        if theme == "city":
            # === URBAN / CITY background ===
            pygame.draw.rect(surface, (22, 20, 28), (0, ground_y, w, h - ground_y))
            bld_off = int(offset_y * 0.95) % 90
            for j in range(-1, 7):
                bx = (j * 78 + bld_off * 0.6) % (w + 60) - 20
                bh = 90 + ((j * 47) % 110)
                bw = 38 + (j % 3) * 7
                pygame.draw.rect(surface, (28, 26, 36), (bx, ground_y - bh, bw, bh))
                for wy in range(ground_y - bh + 12, ground_y - 6, 11):
                    for wx in range(4, bw - 4, 8):
                        if ((j + wy) % 3 != 0):
                            pygame.draw.rect(surface, (255, 200, 90), (bx + wx, wy, 3, 2))
            road_off = int(offset_y * 1.3) % 48
            for i in range(-1, 5):
                ry = ground_y + 8 + ((i * 48 + road_off) % 80)
                pygame.draw.line(surface, (90, 85, 70), (0, ry), (w, ry), 2)
                for dx in range(0, w, 28):
                    pygame.draw.line(surface, (140, 135, 100), (dx, ry + 16), (dx + 12, ry + 16), 1)
            neon_off = int(offset_y * 0.4) % 60
            for i in range(2):
                ny = ground_y - 30 + ((neon_off + i * 25) % 55)
                pygame.draw.line(surface, (90, 60, 200), (0, ny), (w, ny), 1)

        elif theme == "space":
            # === DEEP SPACE ===
            # Almost no ground, heavy starfield + nebulae
            pygame.draw.rect(surface, (5, 5, 15), (0, ground_y, w, h - ground_y))
            # Nebulae
            neb_off = int(offset_y * 0.3) % 120
            for j in range(3):
                nx = (j * 140 + neb_off) % w
                pygame.draw.ellipse(surface, (20, 10, 40), (nx, ground_y - 50, 180, 80), 0)
            # Extra dense stars
            for i in range(60):
                sx = (17 * i + 5) % w
                sy = int((i * 13 + offset_y * 0.1) % h)
                pygame.draw.circle(surface, (220, 230, 255), (sx, sy), 1 if i % 5 else 2)

        elif theme == "water":
            # === WATER PLANET ===
            pygame.draw.rect(surface, (10, 30, 70), (0, ground_y, w, h - ground_y))
            # Deep waves
            wave_off = offset_y * 1.2
            for k in range(8):
                wy = ground_y + (k * 5)
                for wx in range(0, w, 4):
                    yoff = math.sin((wx + wave_off + k * 30) * 0.06) * (3 + k % 2)
                    pygame.draw.circle(surface, (15, 60, 95), (wx, int(wy + yoff)), 2)
            # Occasional bubbles or light rays
            for i in range(5):
                bx = (i * 97 + offset_y * 0.4) % w
                pygame.draw.line(surface, (80, 140, 200), (bx, ground_y - 20), (bx + 5, ground_y + 30), 1)

        elif theme == "asteroid":
            # === ASTEROID FIELDS ===
            pygame.draw.rect(surface, (25, 25, 30), (0, ground_y, w, h - ground_y))
            # Floating rocks/debris
            ast_off = int(offset_y * 0.8) % 110
            for j in range(8):
                ax = (j * 65 + ast_off) % (w + 30) - 15
                size = 8 + (j % 5) * 3
                ay = ground_y - 40 + (j * 11 % 30)
                pygame.draw.ellipse(surface, (60, 55, 50), (ax, ay, size, size - 2))
                pygame.draw.ellipse(surface, (40, 38, 35), (ax + 2, ay + 1, size - 3, size - 4))
            # More stars, sparse
            for i in range(40):
                sx = (23 * i) % w
                sy = int((i * 19 + offset_y * 0.25) % (h * 0.6))
                pygame.draw.circle(surface, (200, 200, 210), (sx, sy), 1)

        elif theme == "sun":
            # === SUN ORBIT ===
            pygame.draw.rect(surface, (60, 20, 5), (0, ground_y, w, h - ground_y))
            # Solar glow / flares
            glow_off = int(offset_y * 0.5) % 80
            for k in range(4):
                gy = ground_y - 30 + (k * 15)
                pygame.draw.ellipse(surface, (200, 80, 20), (0, gy, w, 40), 0)
            # Hot particles
            for i in range(25):
                px = (i * 19 + offset_y * 1.5) % w
                py = ground_y + ((i * 7) % 50) - 10
                pygame.draw.circle(surface, (255, 200, 50), (px, py), 2 if i % 3 == 0 else 1)

        elif theme == "gun":
            # === GUN FIELD ===
            pygame.draw.rect(surface, (35, 38, 45), (0, ground_y, w, h - ground_y))
            # Weapon platforms / turrets scrolling
            gun_off = int(offset_y * 1.0) % 85
            for j in range(6):
                gx = (j * 72 + gun_off) % (w + 40) - 20
                # Base platform
                pygame.draw.rect(surface, (50, 52, 60), (gx, ground_y - 25, 28, 30))
                # Gun barrels
                pygame.draw.rect(surface, (70, 70, 75), (gx + 5, ground_y - 35, 4, 12))
                pygame.draw.rect(surface, (70, 70, 75), (gx + 18, ground_y - 35, 4, 12))
                # Warning lights
                if j % 2 == 0:
                    pygame.draw.circle(surface, (255, 50, 50), (gx + 14, ground_y - 10), 3)

        else:
            # === Default COASTAL ===
            pygame.draw.rect(surface, (18, 48, 62), (0, ground_y, w, h - ground_y))
            wave_off = offset_y * 1.05
            for k in range(5):
                wy = ground_y + 6 + k * 7
                for wx in range(0, w, 3):
                    yoff = math.sin((wx + wave_off * 0.8 + k * 40) * 0.045) * 2.5
                    pygame.draw.circle(surface, (28, 72, 85), (wx, int(wy + yoff)), 1)
            str_off = int(offset_y * 1.15) % 70
            for i in range(-2, 5):
                sx = ((i * 82 + str_off) % (w + 50)) - 15
                pygame.draw.rect(surface, (35, 55, 48), (sx, ground_y - 18, 32, 22))
                pygame.draw.line(surface, (18, 30, 26), (sx + 5, ground_y - 12), (sx + 22, ground_y - 5), 1)
                if i % 2 == 0:
                    pygame.draw.rect(surface, (55, 68, 55), (sx + 8, ground_y - 28, 6, 12))
            pygame.draw.line(surface, (45, 80, 70), (0, ground_y + 2), (w, ground_y + 2), 2)

        # Common horizon haze strip
        haze = (42, 52, 68) if theme in ("city", "gun") else (30, 65, 75)
        pygame.draw.rect(surface, haze, (0, ground_y - 14, w, 16))

        # === Moving lights / animated effects for all themes (creative and fitting) ===
        light_off = offset_y * 1.5
        pulse = 0.6 + 0.4 * math.sin(offset_y * 0.03)
        if theme == "space":
            # Moving distant ship lights / comets
            for i in range(5):
                lx = (i * 97 + light_off * 0.6) % w
                ly = (h * 0.2 + (i * 37) % 80)
                pygame.draw.circle(surface, (255, 255, 220), (lx, int(ly)), int(2 * pulse))
                pygame.draw.line(surface, (180, 200, 255), (lx - 15, ly), (lx + 5, ly), 1)
        elif theme == "water":
            # Bubbles and light rays moving up
            for i in range(7):
                lx = (i * 71 + light_off * 0.4) % w
                ly = (ground_y - 30 + (i * 23 + int(light_off * 0.8)) % 120) % (ground_y + 20)
                pygame.draw.circle(surface, (150, 220, 255), (lx, int(ly)), 2)
                if i % 2 == 0:
                    pygame.draw.line(surface, (100, 180, 220), (lx, ly - 8), (lx, ly + 5), 1)
        elif theme == "asteroid":
            # Drifting asteroid highlight lights / sparks
            for i in range(6):
                lx = (i * 83 + light_off * 0.9) % w
                ly = (h * 0.55 + (i * 19) % 60)
                pygame.draw.circle(surface, (220, 180, 120), (lx, int(ly)), int(3 * pulse))
                pygame.draw.circle(surface, (255, 220, 150), (lx, int(ly)), 1)
        elif theme == "sun":
            # Intense moving solar flares and hot spots
            for i in range(8):
                lx = (i * 55 + light_off * 1.8) % w
                ly = (ground_y - 60 + (i * 15) % 70)
                flare_size = int(4 + 3 * math.sin((light_off + i) * 0.1))
                pygame.draw.circle(surface, (255, 150, 30), (lx, int(ly)), flare_size)
                pygame.draw.circle(surface, (255, 230, 100), (lx, int(ly)), max(1, flare_size - 2))
        elif theme == "gun":
            # Scanning searchlights and weapon flashes moving across
            for i in range(4):
                lx = (i * 110 + light_off * 1.1) % (w + 50)
                ly = ground_y - 45 + (i % 2) * 15
                pygame.draw.line(surface, (255, 200, 50), (lx, ly), (lx + 40, ly + 5), 2)
                pygame.draw.circle(surface, (255, 120, 20), (lx + 20, ly + 2), int(3 * pulse))
        else:
            # Coast default: moving horizon glints
            for i in range(4):
                lx = (i * 120 + light_off * 0.7) % w
                ly = ground_y - 20
                pygame.draw.circle(surface, (200, 240, 200), (lx, ly), int(2 + pulse))
