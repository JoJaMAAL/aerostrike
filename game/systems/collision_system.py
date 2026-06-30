"""Layer-based collision detection."""

from __future__ import annotations

from game.core.event_bus import EventBus
from game.entities.boss import Boss
from game.entities.enemy import Enemy
from game.entities.pickup import Pickup
from game.entities.player_ship import PlayerShip
from game.entities.survivor import Survivor
from game.systems.effects_system import EffectsSystem
from game.systems.weapon_system import WeaponSystem


class CollisionSystem:
    def __init__(self, events: EventBus, effects: EffectsSystem) -> None:
        self.events = events
        self.effects = effects

    def update(
        self,
        player: PlayerShip,
        weapons: WeaponSystem,
        enemies: list[Enemy],
        boss: Boss | None,
        mid_boss: Boss | None,
        pickups: list[Pickup],
        survivors: list[Survivor],
    ) -> list[Pickup]:
        collected: list[Pickup] = []

        for proj in list(weapons.projectiles):
            if not proj.active:
                continue
            if proj.team == "player":
                hit = self._player_projectile_hits(proj, enemies, boss, mid_boss)
                if hit:
                    proj.active = False
            elif proj.team == "enemy" and player.active:
                if not player.invulnerable:
                    if self._absorb_with_side_shields(player, proj, proj.damage):
                        proj.active = False
                        self.effects.shake(0.05, 2)
                    elif player.collides_with(proj):
                        player.apply_damage(proj.damage)
                        self.events.emit("player_damaged", amount=proj.damage)
                        proj.active = False
                        self.effects.shake(0.1, 3)

        for enemy in enemies:
            if enemy.active and player.active and player.collides_with(enemy):
                if not player.invulnerable:
                    if self._absorb_with_side_shields(player, enemy, enemy.collision_damage):
                        self.effects.shake(0.08, 3)
                    else:
                        player.apply_damage(enemy.collision_damage)
                        self.events.emit("player_damaged", amount=enemy.collision_damage)
                        self.effects.shake(0.12, 5)
                enemy.take_damage(999)

        for b in [b for b in [boss, mid_boss] if b]:
            if b.active and player.active and player.collides_with(b):
                if not player.invulnerable:
                    if self._absorb_with_side_shields(player, b, b.collision_damage):
                        self.effects.shake(0.1, 4)
                    else:
                        player.apply_damage(b.collision_damage)
                        self.events.emit("player_damaged", amount=b.collision_damage)
                        self.effects.shake(0.15, 6)

        for pickup in pickups:
            if pickup.active and pickup.collides_with(player):
                collected.append(pickup)
                pickup.active = False

        return collected

    def _player_projectile_hits(
        self, proj, enemies: list[Enemy], boss: Boss | None, mid_boss: Boss | None = None
    ) -> bool:
        for enemy in enemies:
            if enemy.active and enemy.collides_with(proj):
                destroyed = enemy.take_damage(proj.damage)
                if destroyed:
                    self.events.emit(
                        "enemy_destroyed",
                        enemy=enemy,
                        counts_for_medal=enemy.counts_for_medal,
                        position=(enemy.position.x, enemy.position.y),
                        drop_table=enemy.drop_table,
                        score=enemy.score,
                    )
                    self.effects.add_explosion(enemy.position.x, enemy.position.y, enemy.color)
                return True
        for b in [b for b in [boss, mid_boss] if b]:
            if b.active and b.collides_with(proj):
                destroyed = b.take_damage(proj.damage)
                if destroyed:
                    self.events.emit(
                        "boss_defeated",
                        boss=b,
                        position=(b.position.x, b.position.y),
                        drop_table=b.drop_table,
                    )
                    self.effects.add_explosion(b.position.x, b.position.y, (200, 80, 255), 25)
                    self.effects.trigger_hit_stop(0.1)
                return True
        return False

    def _absorb_with_side_shields(self, player: PlayerShip, thing, damage: float) -> bool:
        """Check if a side shield can absorb the hit instead of the player."""
        if not player.side_shields:
            return False
        thing_pos = getattr(thing, 'position', player.position)
        for s in player.side_shields[:]:
            dist = s['pos'].distance_to(thing_pos)
            if dist < 14:  # shield hit radius
                s['hp'] -= damage
                if s['hp'] <= 0:
                    player.side_shields.remove(s)
                    self.effects.add_explosion(s['pos'].x, s['pos'].y, (80, 180, 255), 6)
                else:
                    self.effects.shake(0.05, 1)
                return True
        return False