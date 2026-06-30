"""Pickup magnetism and collection effects."""

from __future__ import annotations

import random

from game.core.data_loader import DataLoader
from game.core.event_bus import EventBus
from game.entities.pickup import Pickup
from game.entities.player_ship import PlayerShip
from game.save.profile_data import ProfileData


class PickupSystem:
    def __init__(self, events: EventBus, loader: DataLoader, profile: ProfileData) -> None:
        self.events = events
        self.loader = loader
        self.profile = profile
        self.pickups: list[Pickup] = []
        self.run_stars = 0
        self.pending_card: str | None = None
        self.ship_parts_earned: dict[str, int] = {}

        events.subscribe("enemy_destroyed", self._on_enemy_destroyed)
        events.subscribe("boss_defeated", self._on_boss_defeated)

    def clear(self) -> None:
        self.pickups.clear()
        self.run_stars = 0
        self.pending_card = None
        self.ship_parts_earned = {}

    def add_pickup(self, pickup: Pickup) -> None:
        self.pickups.append(pickup)

    def _on_enemy_destroyed(self, drop_table: str, position: tuple, **_) -> None:
        from game.systems.drop_system import DropSystem

        drops = DropSystem(self.loader, self.events, self.profile.data.get("pity_card_counter", 0))
        for p in drops.roll_drops(drop_table, position[0], position[1]):
            self.pickups.append(p)

    def _on_boss_defeated(self, drop_table: str, position: tuple, **_) -> None:
        from game.systems.drop_system import DropSystem

        drops = DropSystem(self.loader, self.events, self.profile.data.get("pity_card_counter", 0))
        for p in drops.roll_drops(drop_table, position[0], position[1]):
            self.pickups.append(p)

    def update(self, player: PlayerShip, dt: float, scroll_speed: float) -> None:
        for pickup in self.pickups:
            if not pickup.active:
                continue
            pickup.velocity.y = scroll_speed * 0.3
            if pickup.magnetizable:
                dist = player.distance_to(pickup)
                if dist < player.magnet_radius:
                    direction = player.position - pickup.position
                    if direction.length_squared() > 1:
                        pickup.position += direction.normalize() * min(400, dist * 3) * dt
            pickup.update(dt)
        self.pickups = [p for p in self.pickups if p.active]

    def apply_pickup(self, pickup: Pickup, player: PlayerShip) -> None:
        ptype = pickup.pickup_type
        if ptype == "stars":
            amount = int(pickup.value * player.stats.star_multiplier)
            self.run_stars += amount
            self.events.emit("star_collected", amount=amount)
        elif ptype == "health":
            player.heal(25)
        elif ptype == "weapon_upgrade":
            player.weapon_level_temp = min(5, player.weapon_level_temp + 1)
            self.events.emit("powerup_collected", pickup_type=ptype, position=(pickup.position.x, pickup.position.y))
        elif ptype == "power_core":
            player.weapon_level_temp = min(5, player.weapon_level_temp + 2)  # bigger boost
            # also slight permanent feel via temp max
            self.events.emit("powerup_collected", pickup_type=ptype, position=(pickup.position.x, pickup.position.y))
        elif ptype == "side_shield":
            player.activate_side_shield()
        elif ptype == "laser":
            player.activate_laser(player.stats.laser_duration)
        elif ptype == "shield":
            player.activate_shield(player.stats.shield_duration)
        elif ptype == "bomb":
            player.add_bomb(1)
        elif ptype == "card_box":
            cards = self.loader.get_cards()
            card = random.choice(cards)
            self.pending_card = card["id"]
            self.profile.data["cards"]["pending"] = card["id"]
            self.events.emit("card_found", card_id=card["id"])
        elif ptype == "ship_part":
            ship_ids = [s for s in self.profile.data["ships"]["parts"]]
            if not ship_ids:
                ship_ids = ["titan", "viper"]
            sid = random.choice(ship_ids)
            self.ship_parts_earned[sid] = self.ship_parts_earned.get(sid, 0) + 1
        self.events.emit(
            "pickup_collected",
            pickup_type=ptype,
            value=pickup.value,
            position=(pickup.position.x, pickup.position.y),
        )

    def draw(self, surface) -> None:
        for p in self.pickups:
            p.draw(surface)
