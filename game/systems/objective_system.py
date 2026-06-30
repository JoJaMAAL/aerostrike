"""Medal and objective tracking."""

from __future__ import annotations

from game.core.event_bus import EventBus


class ObjectiveSystem:
    MEDALS = ("kills_100", "humans_100", "stars_100", "no_damage")

    def __init__(self, events: EventBus, total_stars_placed: int = 0) -> None:
        self.events = events
        self.total_enemies_required = 0
        self.enemies_destroyed = 0
        self.total_humans = 0
        self.humans_rescued = 0
        self.total_stars_spawned = total_stars_placed
        self.stars_collected = 0
        self.player_was_hit = False
        self.stage_complete = False
        self.boss_defeated = False

        events.subscribe("enemy_destroyed", self._on_enemy_destroyed)
        events.subscribe("human_rescued", self._on_human_rescued)
        events.subscribe("star_collected", self._on_star_collected)
        events.subscribe("player_damaged", self._on_player_damaged)
        events.subscribe("boss_defeated", self._on_boss_defeated)

    def register_enemy_spawn(self, counts_for_medal: bool) -> None:
        if counts_for_medal:
            self.total_enemies_required += 1

    def register_human_spawn(self) -> None:
        self.total_humans += 1

    def register_star_spawn(self, count: int = 1) -> None:
        self.total_stars_spawned += count

    def _on_enemy_destroyed(self, counts_for_medal: bool = True, **_) -> None:
        if counts_for_medal:
            self.enemies_destroyed += 1

    def _on_human_rescued(self, **_) -> None:
        self.humans_rescued += 1

    def _on_star_collected(self, amount: int = 1, **_) -> None:
        self.stars_collected += amount

    def _on_player_damaged(self, **_) -> None:
        self.player_was_hit = True

    def _on_boss_defeated(self, **_) -> None:
        self.boss_defeated = True

    def evaluate_medals(self) -> list[str]:
        medals = []
        if self.total_enemies_required > 0 and self.enemies_destroyed >= self.total_enemies_required:
            medals.append("kills_100")
        if self.total_humans > 0 and self.humans_rescued >= self.total_humans:
            medals.append("humans_100")
        if self.total_stars_spawned > 0 and self.stars_collected >= self.total_stars_spawned:
            medals.append("stars_100")
        if not self.player_was_hit and self.stage_complete:
            medals.append("no_damage")
        return medals

    def get_status_text(self) -> list[str]:
        return [
            f"Enemies: {self.enemies_destroyed}/{self.total_enemies_required}",
            f"Rescued: {self.humans_rescued}/{self.total_humans}",
            f"Stars: {self.stars_collected}/{self.total_stars_spawned}",
            f"No Hit: {'NO' if self.player_was_hit else 'OK'}",
        ]