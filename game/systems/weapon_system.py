"""Weapon firing and projectile management."""

from __future__ import annotations

import math
import random

import pygame

from game.core.data_loader import DataLoader
from game.entities.entity import Entity
from game.entities.player_ship import PlayerShip
from game.entities.entity import Projectile
from game.entities.enemy import Enemy
from game.entities.boss import Boss


class WeaponSystem:
    def __init__(self, loader: DataLoader) -> None:
        self.loader = loader
        self.projectiles: list[Projectile] = []

    def clear(self) -> None:
        self.projectiles.clear()

    def _spawn_projectile(
        self,
        x: float,
        y: float,
        angle: float,
        weapon: dict,
        team: str,
        damage_mult: float = 1.0,
        homing_target: Entity | None = None,
    ) -> Projectile:
        proj_def = self.loader.get_projectile(weapon["projectile_type"])
        speed = proj_def["speed"]
        vx = math.sin(angle) * speed
        vy = -math.cos(angle) * speed
        if team == "enemy":
            vy = abs(vy)
        damage = weapon["damage"] * damage_mult
        p = Projectile(
            x,
            y,
            vx,
            vy,
            damage,
            weapon["projectile_type"],
            team,
            radius=proj_def["radius"],
            homing=weapon.get("homing", False),
        )
        p.color = tuple(proj_def.get("color", [200, 200, 200]))
        p.homing_target = homing_target
        self.projectiles.append(p)
        return p

    def fire_weapon(
        self,
        carrier: Entity,
        weapon_id: str,
        damage_mult: float = 1.0,
        fire_interval_mult: float = 1.0,
        target: Entity | None = None,
    ) -> None:
        try:
            weapon = self.loader.get_weapon(weapon_id)
        except KeyError:
            return
        cooldown_key = weapon_id
        cooldown = carrier.fire_cooldown if hasattr(carrier, "fire_cooldown") else 0
        interval = weapon["fire_interval"] * fire_interval_mult
        if isinstance(carrier, (PlayerShip,)):
            if carrier.fire_cooldowns.get(cooldown_key, 0) > 0:
                return
            carrier.fire_cooldowns[cooldown_key] = max(0.05, interval - carrier.stats.fire_rate)
        elif cooldown > 0:
            return
        else:
            if hasattr(carrier, "fire_cooldown"):
                carrier.fire_cooldown = interval

        muzzle_offsets = {
            "center": (0, -carrier.radius),
            "left": (-18, -8),
            "right": (18, -8),
        }
        spread = weapon.get("spread", 0)
        pattern = weapon.get("pattern")

        if pattern == "radial" and not isinstance(carrier, PlayerShip):
            # Cool radial bullet hell for bosses
            num = 5
            base_angle = random.uniform(0, math.pi * 2)
            for i in range(num):
                angle = base_angle + (i * 2 * math.pi / num)
                self._spawn_projectile(
                    carrier.position.x,
                    carrier.position.y + 10,
                    angle,
                    weapon,
                    carrier.team,
                    damage_mult,
                    homing_target=None,
                )
            return

        for _ in range(weapon.get("projectiles_per_shot", 1)):
            for muzzle in weapon.get("muzzle_points", ["center"]):
                ox, oy = muzzle_offsets.get(muzzle, (0, 0))
                angle = random.uniform(-spread, spread)
                proj = self._spawn_projectile(
                    carrier.position.x + ox,
                    carrier.position.y + oy,
                    angle,
                    weapon,
                    carrier.team,
                    damage_mult,
                    homing_target=target,
                )
                # Apply dynamic power colors for player (after spawn to avoid scope issues)
                if carrier.team == "player":
                    if hasattr(carrier, "get_power_level"):
                        tier = carrier.get_power_level()
                    else:
                        tier = 0
                    ptype = weapon.get("projectile_type", "")
                    if ptype == "player_bullet_small":
                        if tier >= 5:
                            proj.color = (255, 215, 0)
                        elif tier >= 4:
                            proj.color = (255, 140, 50)
                        elif tier >= 3:
                            proj.color = (255, 70, 70)
                        elif tier >= 2:
                            proj.color = (80, 255, 120)
                        elif tier >= 1:
                            proj.color = (100, 220, 255)
                        else:
                            proj.color = (120, 200, 255)
                    elif ptype == "player_missile":
                        if tier >= 4:
                            proj.color = (255, 200, 50)
                        elif tier >= 2:
                            proj.color = (255, 140, 80)

    def update_player_weapons(self, player: PlayerShip, enemies: list[Enemy], boss: Boss | None, mid_boss: Boss | None = None, firing: bool = False) -> None:
        if firing:
            dmg = 1.0 + player.weapon_level_temp * 0.15
            self.fire_weapon(player, "main_cannon", damage_mult=dmg * (player.stats.main_damage / 10))

            if player.stats.wing_count > 0:
                for i in range(player.stats.wing_count):
                    self.fire_weapon(player, "wing_cannon", damage_mult=player.stats.wing_damage / 8)

        # Missiles and laser can be independent (powerup style) or also gated; keep auto for missiles
        missile_cd = player.fire_cooldowns.get("missile", 0)
        if player.stats.missile_damage > 0:
            if missile_cd <= 0:
                target = self._nearest_enemy(player, enemies, boss, mid_boss)
                if target:
                    self.fire_weapon(
                        player,
                        "missile",
                        damage_mult=player.stats.missile_damage / 45,
                        target=target,
                    )
                    player.fire_cooldowns["missile"] = player.stats.missile_cooldown

        if player.laser_timer > 0:
            self._fire_laser(player, enemies, boss, mid_boss)

    def _fire_laser(self, player: PlayerShip, enemies: list[Enemy], boss: Boss | None, mid_boss: Boss | None = None) -> None:
        beam_x = player.position.x
        for e in enemies:
            if e.active and abs(e.position.x - beam_x) < 20 and e.position.y < player.position.y:
                e.take_damage(player.stats.laser_damage * (1 / 60))
        if boss and boss.active and abs(boss.position.x - beam_x) < boss.radius:
            boss.take_damage(player.stats.laser_damage * (1 / 60))
        if mid_boss and mid_boss.active and abs(mid_boss.position.x - beam_x) < mid_boss.radius:
            mid_boss.take_damage(player.stats.laser_damage * (1 / 60))

    def update_enemy_weapons(self, enemies: list[Enemy], boss: Boss | None, dt: float, mid_boss: Boss | None = None) -> None:
        for enemy in enemies:
            if not enemy.active or not enemy.weapon_pattern:
                continue
            enemy.fire_cooldown -= dt
            if enemy.fire_cooldown <= 0:
                self.fire_weapon(enemy, enemy.weapon_pattern)
                enemy.fire_cooldown = self.loader.get_weapon(enemy.weapon_pattern)["fire_interval"]

        if boss and boss.active and boss.entered:
            phase = boss.update_phase()
            interval_mult = phase.get("fire_interval_mult", 1.0)
            boss.fire_cooldown -= dt
            weapon_id = phase.get("weapon", "boss_salvo")
            if boss.fire_cooldown <= 0:
                self.fire_weapon(boss, weapon_id, fire_interval_mult=interval_mult)
                boss.fire_cooldown = self.loader.get_weapon(weapon_id)["fire_interval"] * interval_mult

        if mid_boss and mid_boss.active and mid_boss.entered:
            phase = mid_boss.update_phase()
            interval_mult = phase.get("fire_interval_mult", 1.0)
            mid_boss.fire_cooldown -= dt
            weapon_id = phase.get("weapon", "boss_salvo")
            if mid_boss.fire_cooldown <= 0:
                self.fire_weapon(mid_boss, weapon_id, fire_interval_mult=interval_mult)
                mid_boss.fire_cooldown = self.loader.get_weapon(weapon_id)["fire_interval"] * interval_mult

    def _nearest_enemy(self, player: PlayerShip, enemies: list[Enemy], boss: Boss | None, mid_boss: Boss | None = None) -> Entity | None:
        best = None
        best_dist = 99999
        for e in enemies:
            if e.active and e.position.y < player.position.y:
                d = player.distance_to(e)
                if d < best_dist:
                    best_dist = d
                    best = e
        if boss and boss.active:
            d = player.distance_to(boss)
            if d < best_dist:
                best = boss
        if mid_boss and mid_boss.active:
            d = player.distance_to(mid_boss)
            if d < best_dist:
                best = mid_boss
        return best

    def update(self, dt: float) -> None:
        for p in self.projectiles:
            p.update(dt)
        self.projectiles = [p for p in self.projectiles if p.active]

    def draw(self, surface: pygame.Surface) -> None:
        for p in self.projectiles:
            p.draw(surface)