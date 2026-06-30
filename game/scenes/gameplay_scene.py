"""Main gameplay scene."""

from __future__ import annotations

import random

import pygame

from game.config import SCREEN_HEIGHT, SCREEN_WIDTH
from game.systems.effects_system import Particle
from game.core.event_bus import EventBus
from game.core.scene_manager import Scene
from game.entities.enemy import Enemy
from game.entities.player_ship import PlayerShip
from game.systems.collision_system import CollisionSystem
from game.systems.effects_system import EffectsSystem
from game.systems.level_controller import LevelController
from game.systems.objective_system import ObjectiveSystem
from game.systems.pickup_system import PickupSystem
from game.systems.rescue_system import RescueSystem
from game.systems.weapon_system import WeaponSystem
from game.ui.hud import HUD


class GameplayScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        self.events = EventBus()
        self.effects = EffectsSystem()
        self.weapons = WeaponSystem(app.loader)
        self.collision = CollisionSystem(self.events, self.effects)
        self.pickups = PickupSystem(self.events, app.loader, app.profile)
        self.rescue = RescueSystem(self.events)
        self.hud = HUD()
        self.paused = False
        self.dead = False
        self.result_data: dict | None = None
        self.bg_offset = 0.0
        self.stage_id = ""
        self.difficulty = "normal"
        self.level: LevelController | None = None
        self.objectives: ObjectiveSystem | None = None
        self.player: PlayerShip | None = None
        self.font = pygame.font.SysFont("dejavusans", 24)
        self.firing = False
        self.shoot_timer = 0.0

        self.events.subscribe("human_rescued", self._on_human_rescued)
        self.events.subscribe("enemy_destroyed", self._on_enemy_destroyed)
        self.events.subscribe("boss_defeated", self._on_boss_defeated)
        self.events.subscribe("player_damaged", self._on_player_hit)
        self.events.subscribe("pickup_collected", self._on_pickup_collected)
        self.events.subscribe("powerup_collected", self._on_powerup_collected)

    def enter(self) -> None:
        ctx = self.app.mission_context
        self.stage_id = ctx.get("stage_id", "stage_01")
        self.difficulty = ctx.get("difficulty", "normal")
        stats = self.app.profile.compute_effective_stats(self.difficulty)
        self.player = PlayerShip(stats)
        cons = self.app.profile.data["consumables"]
        if cons.get("laser", 0) > 0:
            self.player.activate_laser(stats.laser_duration)
            cons["laser"] -= 1
        if cons.get("shield", 0) > 0:
            self.player.activate_shield(stats.shield_duration)
            cons["shield"] -= 1
        if cons.get("bomb", 0) > 0:
            self.player.bomb_count += cons["bomb"]
            cons["bomb"] = 0

        stage = self.app.loader.load_level(self.stage_id)
        self.objectives = ObjectiveSystem(self.events, stage.get("star_pickups_placed", 0))
        self.pickups.clear()
        self.rescue.clear()
        self.weapons.clear()
        self.level = LevelController(
            self.stage_id,
            self.difficulty,
            self.app.loader,
            self.events,
            self.objectives,
            self.pickups,
            self.rescue,
        )
        self.paused = False
        self.dead = False
        self.result_data = None
        self.bg_offset = 0.0
        self.shoot_timer = 0.0
        level_data = self.app.loader.load_level(self.stage_id)
        theme = level_data.get("theme", "coast")
        if self.app.sound:
            self.app.sound.start_music(theme)

    def _on_human_rescued(self, reward_stars: int = 0, **_) -> None:
        self.pickups.run_stars += reward_stars
        self.effects.add_text(
            self.player.position.x,
            self.player.position.y - 30,
            f"+{reward_stars} rescue stars",
            (120, 255, 180),
        )

    def _on_enemy_destroyed(self, **_) -> None:
        if self.app.sound:
            self.app.sound.play_explode()

    def _on_boss_defeated(self, **_) -> None:
        if self.app.sound:
            if hasattr(self.app.sound, "play_boss_explode"):
                self.app.sound.play_boss_explode()
            else:
                self.app.sound.play_explode()

    def _on_player_hit(self, **_) -> None:
        if self.app.sound:
            self.app.sound.play_hit()

    def _on_pickup_collected(self, pickup_type: str = "", **_) -> None:
        if not self.app.sound:
            return
        if pickup_type in ("shield", "side_shield", "laser", "bomb"):
            self.app.sound.play_shield()
        else:
            self.app.sound.play_pickup()

    def _on_powerup_collected(self, **_) -> None:
        if self.app.sound:
            self.app.sound.play_powerup()

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.paused = not self.paused
                if self.app.sound:
                    if self.paused:
                        self.app.sound.pause()
                    else:
                        self.app.sound.unpause()
            elif event.key == pygame.K_b:
                self._activate_bomb()
            elif event.key == pygame.K_l:
                if self.player and self.player.laser_timer <= 0:
                    self.player.activate_laser(self.player.stats.laser_duration)
            elif event.key == pygame.K_h:
                if self.player and self.player.shield_timer <= 0:
                    self.player.activate_shield(self.player.stats.shield_duration)
            elif event.key == pygame.K_SPACE:
                self.firing = True
        elif event.type == pygame.KEYUP:
            if event.key == pygame.K_SPACE:
                self.firing = False
        # Mouse motion target disabled in favor of responsive keyboard controls (WASD/arrows)
        # If desired, re-enable hybrid here.

    def _activate_bomb(self) -> None:
        if not self.player or self.player.bomb_count <= 0:
            return
        self.player.bomb_count -= 1
        radius = self.player.stats.bomb_radius
        damage = self.player.stats.bomb_damage
        for enemy in self.level.enemies:
            if enemy.active and self.player.position.distance_to(enemy.position) < radius:
                if enemy.take_damage(damage):
                    self.events.emit(
                        "enemy_destroyed",
                        enemy=enemy,
                        counts_for_medal=enemy.counts_for_medal,
                        position=(enemy.position.x, enemy.position.y),
                        drop_table=enemy.drop_table,
                        score=enemy.score,
                    )
                    self.effects.add_explosion(enemy.position.x, enemy.position.y, enemy.color)
        if self.level.boss and self.level.boss.active:
            if self.player.position.distance_to(self.level.boss.position) < radius + self.level.boss.radius:
                if self.level.boss.take_damage(damage):
                    self.events.emit(
                        "boss_defeated",
                        boss=self.level.boss,
                        position=(self.level.boss.position.x, self.level.boss.position.y),
                        drop_table=self.level.boss.drop_table,
                    )
                    self.effects.add_explosion(
                        self.level.boss.position.x,
                        self.level.boss.position.y,
                        (200, 80, 255),
                        25,
                    )
        if self.level.mid_boss and self.level.mid_boss.active:
            if self.player.position.distance_to(self.level.mid_boss.position) < radius + self.level.mid_boss.radius:
                if self.level.mid_boss.take_damage(damage):
                    self.events.emit(
                        "boss_defeated",
                        boss=self.level.mid_boss,
                        position=(self.level.mid_boss.position.x, self.level.mid_boss.position.y),
                        drop_table=self.level.mid_boss.drop_table,
                    )
                    self.effects.add_explosion(
                        self.level.mid_boss.position.x,
                        self.level.mid_boss.position.y,
                        (200, 80, 255),
                        25,
                    )
        self.effects.shake(0.3, 10)

    def update(self, dt: float) -> None:
        if self.paused or self.dead or self.result_data:
            if self.result_data:
                self._go_result()
            return

        dt = self.effects.update(dt)
        if dt <= 0:
            return

        self.bg_offset += self.level.scroll_speed * dt
        self.level.update(dt, self.player)
        if self.level.boss and self.level.boss.active and not getattr(self.level.boss, "warning_played", False):
            self.level.boss.warning_played = True
            if self.app.sound and hasattr(self.app.sound, "play_warning"):
                self.app.sound.play_warning()
        if self.level.mid_boss and self.level.mid_boss.active and not getattr(self.level.mid_boss, "warning_played", False):
            self.level.mid_boss.warning_played = True
            if self.app.sound and hasattr(self.app.sound, "play_warning"):
                self.app.sound.play_warning()
        self.player.update(dt)

        # Enemy engine glow/trail particles (for cooler visuals)
        for e in (self.level.enemies if self.level else []):
            if e.active and e.layer != "ground" and random.random() < 0.55:
                ex, ey = e.position.x, e.position.y + 6
                self.effects.particles.append(
                    Particle(ex + random.uniform(-4,4), ey, random.uniform(-6,6), random.uniform(25,60), 0.22, (255,140,50), 1)
                )

        # Engine trail particles (always on for cool SkyForce look)
        if self.player and random.random() < 0.85:
            tx = self.player.position.x + random.uniform(-3, 3)
            ty = self.player.position.y + 14
            self.effects.particles.append(
                Particle(
                    tx, ty,
                    random.uniform(-8, 8), random.uniform(20, 55),
                    random.uniform(0.18, 0.38),
                    (60, 190, 255),
                    random.randint(1, 2)
                )
            )

        # Keyboard movement (WASD / arrows) - direct responsive control
        keys = pygame.key.get_pressed()
        dx = dy = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1.0
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= 1.0
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += 1.0
        if (dx or dy) and self.player:
            self.player.apply_keyboard_move(dx, dy, dt)

        for key in list(self.player.fire_cooldowns.keys()):
            self.player.fire_cooldowns[key] = max(0, self.player.fire_cooldowns[key] - dt)

        active_boss = self.level.boss if self.level and self.level.boss and self.level.boss.active else None
        active_mid = self.level.mid_boss if self.level and self.level.mid_boss and self.level.mid_boss.active else None
        self.weapons.update_player_weapons(self.player, self.level.enemies, active_boss, active_mid, firing=self.firing)
        self.weapons.update_enemy_weapons(self.level.enemies, active_boss, dt, mid_boss=active_mid)

        # Shoot sound + muzzle (controlled rate)
        if self.firing and self.player:
            self.shoot_timer -= dt
            if self.shoot_timer <= 0:
                if self.app.sound:
                    self.app.sound.play_shoot()
                self.shoot_timer = 0.065
            if random.random() < 0.65:
                px = self.player.position.x
                py = self.player.position.y - 19
                self.effects.add_muzzle_flash(px, py, 2)
        self.weapons.update(dt)
        self.pickups.update(self.player, dt, self.level.scroll_speed)

        # Spawn kamikaze support when final end boss is damaged (makes end boss harder)
        if self.level and self.level.boss and self.level.boss.active and self.level.boss.hp_ratio < 0.6:
            if random.random() < 0.015:  # occasional spawns
                k = Enemy(
                    "kamikaze",
                    self.level.boss.position.x + random.randint(-80, 80),
                    self.level.boss.position.y + 30,
                    "dive",
                    self.app.loader,
                    self.level.diff_mult.get("hp", 1.0)
                )
                k.theme = self.level.stage.get("theme", "coast")
                self.level.enemies.append(k)
        self.rescue.update(self.player, dt)

        collected = self.collision.update(
            self.player,
            self.weapons,
            self.level.enemies,
            self.level.boss,
            self.level.mid_boss,
            self.pickups.pickups,
            self.rescue.survivors,
        )
        for pickup in collected:
            self.pickups.apply_pickup(pickup, self.player)
            label = pickup.pickup_type
            col = (255, 255, 150)
            if pickup.pickup_type in ("weapon_upgrade", "power_core"):
                label = "POWER UP!"
                col = (255, 220, 80)
                # Force refresh bullet color awareness
                if hasattr(self.player, 'weapon_level_temp'):
                    pass
            self.effects.add_text(pickup.position.x, pickup.position.y, label, col)

        if not self.player.active:
            self.dead = True
            self._finalize_result(success=False)
        elif self.level.level_complete:
            self._finalize_result(success=True)

    def _finalize_result(self, success: bool) -> None:
        if self.app.sound:
            self.app.sound.stop_music()
        assert self.objectives and self.level
        self.objectives.stage_complete = success
        medals = self.objectives.evaluate_medals() if success else []
        stage = self.app.loader.load_level(self.stage_id)
        reward = stage.get("reward_table", {})
        stars = self.pickups.run_stars
        if success:
            stars += reward.get("completion_stars", 50)
            stars += len(medals) * reward.get("medal_bonus", 25)
        card_id = self.pickups.pending_card if success else None
        self.result_data = {
            "success": success,
            "stage_id": self.stage_id,
            "difficulty": self.difficulty,
            "medals": medals,
            "stars_earned": stars,
            "ship_parts": dict(self.pickups.ship_parts_earned),
            "card_id": card_id,
            "objective_lines": self.objectives.get_status_text(),
        }

    def _go_result(self) -> None:
        from game.scenes.result_scene import ResultScene

        self.app.scene_manager.switch(ResultScene(self.app, self.result_data))

    def draw(self, surface: pygame.Surface) -> None:
        offset = self.effects.get_offset()
        draw_surface = surface
        if offset != (0, 0):
            draw_surface = surface.copy()

        if self.level:
            self.level.draw_background(draw_surface, self.bg_offset)
        for enemy in self.level.enemies if self.level else []:
            enemy.draw(draw_surface)
        if self.level and self.level.boss:
            self.level.boss.draw(draw_surface)
        if self.level and self.level.mid_boss:
            self.level.mid_boss.draw(draw_surface)
        self.rescue.draw(draw_surface)
        self.pickups.draw(draw_surface)
        self.weapons.draw(draw_surface)
        if self.player:
            self.player.draw(draw_surface)
        self.effects.draw(draw_surface, self.font)

        if offset != (0, 0):
            surface.blit(draw_surface, offset)

        if self.objectives and self.player:
            boss_name = None
            boss_ratio = None
            if self.level and self.level.boss and self.level.boss.active:
                boss_name = self.level.boss.name
                boss_ratio = self.level.boss.hp_ratio
            elif self.level and self.level.mid_boss and self.level.mid_boss.active:
                boss_name = self.level.mid_boss.name
                boss_ratio = self.level.mid_boss.hp_ratio
            self.hud.draw(
                surface,
                self.pickups.run_stars,
                self.objectives.get_status_text(),
                boss_name,
                boss_ratio,
                self.player.bomb_count,
                self.player.shield_timer > 0,
                self.player.laser_timer > 0,
                bool(self.player.side_shields),
                self.level.elapsed if self.level else 0,
            )

        if self.paused:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            surface.blit(overlay, (0, 0))
            txt = self.font.render("PAUSED - ESC resume", True, (255, 255, 255))
            surface.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, SCREEN_HEIGHT // 2))

        controls = self.hud.small_font.render("Arrows/WASD: move | SPACE: shoot | B: bomb | L: laser | H: shield | ESC: pause", True, (140, 160, 190))
        surface.blit(controls, (10, SCREEN_HEIGHT - 24))
