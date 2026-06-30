"""Enemy drop tables with pity modifier for cards."""

from __future__ import annotations

import random

from game.core.data_loader import DataLoader
from game.core.event_bus import EventBus
from game.entities.pickup import Pickup


class DropSystem:
    def __init__(self, loader: DataLoader, events: EventBus, pity_counter: int = 0) -> None:
        self.loader = loader
        self.events = events
        self.pity_counter = pity_counter
        self.rules = loader.get_progression_rules()["card_rules"]

    def roll_drops(self, table_id: str, x: float, y: float) -> list[Pickup]:
        table = self.loader.get_drop_table(table_id)
        pickups: list[Pickup] = []
        for drop in table["drops"]:
            chance = drop["chance"]
            if drop["type"] == "card_box":
                pity_bonus = min(
                    0.2,
                    self.pity_counter * self.rules.get("pity_bonus_per_stage", 0.02),
                )
                chance += pity_bonus
            if random.random() <= chance:
                if drop["type"] == "stars":
                    amount = random.randint(
                        drop.get("amount_min", 1),
                        drop.get("amount_max", 3),
                    )
                    pickups.append(Pickup("stars", x, y, amount))
                else:
                    pickups.append(Pickup(drop["type"], x, y))
        return pickups