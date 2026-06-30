"""Survivor rescue zones."""

from __future__ import annotations

from game.core.event_bus import EventBus
from game.entities.player_ship import PlayerShip
from game.entities.survivor import Survivor


class RescueSystem:
    def __init__(self, events: EventBus) -> None:
        self.events = events
        self.survivors: list[Survivor] = []

    def clear(self) -> None:
        self.survivors.clear()

    def add_survivor(self, survivor: Survivor) -> None:
        self.survivors.append(survivor)
        self.events.emit("human_spawned")

    def update(self, player: PlayerShip, dt: float) -> None:
        for survivor in self.survivors:
            if not survivor.active or survivor.rescued:
                continue
            dist = player.distance_to(survivor)
            if dist <= survivor.zone_radius:
                survivor.rescue_progress += dt * player.stats.rescue_speed
                if survivor.rescue_progress >= survivor.required_hover_time:
                    survivor.rescued = True
                    survivor.active = False
                    self.events.emit(
                        "human_rescued",
                        reward_stars=survivor.reward_stars,
                    )
            else:
                survivor.rescue_progress = max(0, survivor.rescue_progress - dt * 2)

    def draw(self, surface) -> None:
        for s in self.survivors:
            s.draw(surface)