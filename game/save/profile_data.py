"""Profile data, upgrades, unlocks, and computed player stats."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from game.config import DIFFICULTY_PROFILES, PROFILE_VERSION
from game.core.data_loader import DataLoader


@dataclass
class EffectivePlayerStats:
    max_hp: float = 100
    start_health_bonus: float = 0
    speed_modifier: float = 1.0
    main_damage: float = 10
    fire_rate: float = 0.0
    wing_damage: float = 0
    wing_count: int = 0
    magnet_radius: float = 90
    missile_damage: float = 0
    missile_cooldown: float = 2.4
    laser_damage: float = 45
    laser_duration: float = 3.0
    shield_duration: float = 3.0
    bomb_damage: float = 220
    bomb_radius: float = 135
    rescue_speed: float = 1.0
    star_multiplier: float = 1.0


def _default_data() -> dict[str, Any]:
    return {
        "version": PROFILE_VERSION,
        "stars": 700,
        "upgrades": {},
        "stages": {},
        "total_medals": 0,
        "ships": {
            "selected": "raptor",
            "unlocked": ["raptor"],
            "parts": {"titan": 0, "viper": 0},
        },
        "technicians": {
            "selected": "mechanic",
            "unlocked": ["mechanic"],
        },
        "consumables": {"laser": 0, "shield": 0, "bomb": 0},
        "cards": {"owned": [], "pending": None},
        "pity_card_counter": 0,
    }


class ProfileData:
    def __init__(self, data: dict[str, Any] | None = None, loader: DataLoader | None = None) -> None:
        self.loader = loader or DataLoader()
        self.data = _default_data()
        if data:
            self._merge_defaults(self.data, data)
        self._normalize()

    @property
    def stars(self) -> int:
        return int(self.data.get("stars", 0))

    @stars.setter
    def stars(self, value: int) -> None:
        self.data["stars"] = max(0, int(value))

    def to_dict(self) -> dict[str, Any]:
        self._normalize()
        return deepcopy(self.data)

    def _merge_defaults(self, target: dict[str, Any], incoming: dict[str, Any]) -> None:
        for key, value in incoming.items():
            if isinstance(value, dict) and isinstance(target.get(key), dict):
                self._merge_defaults(target[key], value)
            else:
                target[key] = deepcopy(value)

    def _normalize(self) -> None:
        self.data["version"] = PROFILE_VERSION
        self.data.setdefault("upgrades", {})
        self.data.setdefault("stages", {})
        self.data.setdefault("total_medals", 0)
        self.data.setdefault("consumables", {})
        for key in ("laser", "shield", "bomb"):
            self.data["consumables"].setdefault(key, 0)
        self.data.setdefault("ships", {})
        self.data["ships"].setdefault("selected", "raptor")
        self.data["ships"].setdefault("unlocked", ["raptor"])
        self.data["ships"].setdefault("parts", {"titan": 0, "viper": 0})
        self.data.setdefault("technicians", {})
        self.data["technicians"].setdefault("selected", "mechanic")
        self.data["technicians"].setdefault("unlocked", ["mechanic"])
        self.data.setdefault("cards", {"owned": [], "pending": None})
        self.data["cards"].setdefault("owned", [])
        self.data["cards"].setdefault("pending", None)
        self.data.setdefault("pity_card_counter", 0)

    def get_upgrade_level(self, upgrade_id: str) -> int:
        return int(self.data["upgrades"].get(upgrade_id, 0))

    def _upgrade_def(self, upgrade_id: str) -> dict[str, Any]:
        for upgrade in self.loader.get_upgrade_defs():
            if upgrade["id"] == upgrade_id:
                return upgrade
        raise KeyError(upgrade_id)

    def upgrade_cost(self, upgrade_id: str) -> int:
        upgrade = self._upgrade_def(upgrade_id)
        level = self.get_upgrade_level(upgrade_id)
        if level >= int(upgrade["max_level"]):
            return -1
        return int(round(upgrade["base_cost"] * (upgrade["growth_factor"] ** level)))

    def purchase_upgrade(self, upgrade_id: str) -> bool:
        cost = self.upgrade_cost(upgrade_id)
        if cost < 0 or self.stars < cost:
            return False
        self.stars -= cost
        self.data["upgrades"][upgrade_id] = self.get_upgrade_level(upgrade_id) + 1
        return True

    def compute_effective_stats(self, difficulty: str = "normal") -> EffectivePlayerStats:
        stats = EffectivePlayerStats()
        for upgrade in self.loader.get_upgrade_defs():
            level = self.get_upgrade_level(upgrade["id"])
            for field, amount in upgrade.get("effect_per_level", {}).items():
                if hasattr(stats, field):
                    setattr(stats, field, getattr(stats, field) + amount * level)

        ship_id = self.data["ships"].get("selected", "raptor")
        ship = self.loader.get_ship(ship_id)
        stats.max_hp *= float(ship.get("base_hp_modifier", 1.0))
        stats.speed_modifier *= float(ship.get("speed_modifier", 1.0))
        stats.main_damage *= float(ship.get("main_weapon_modifier", 1.0))
        stats.wing_count = int(stats.wing_count)
        stats.missile_cooldown = max(0.55, stats.missile_cooldown)

        tech = self._selected_technician()
        if tech:
            for field, amount in tech.get("effect", {}).items():
                if not hasattr(stats, field):
                    continue
                current = getattr(stats, field)
                if field in ("magnet_radius", "bomb_damage", "star_multiplier", "rescue_speed"):
                    setattr(stats, field, current * (1 + amount))
                else:
                    setattr(stats, field, current + amount)

        difficulty_profile = DIFFICULTY_PROFILES.get(difficulty, DIFFICULTY_PROFILES["normal"])
        stats.max_hp = max(1, stats.max_hp)
        stats.main_damage = max(1, stats.main_damage)
        stats.bomb_damage *= 1.0 / max(0.8, difficulty_profile.get("hp", 1.0) * 0.35)
        return stats

    def _selected_technician(self) -> dict[str, Any] | None:
        selected = self.data["technicians"].get("selected")
        for tech in self.loader.get_technicians():
            if tech["id"] == selected:
                return tech
        return None

    def _stage_key(self, stage_id: str, difficulty: str) -> str:
        return f"{stage_id}:{difficulty}"

    def get_stage_progress(self, stage_id: str, difficulty: str) -> dict[str, Any]:
        return deepcopy(self.data["stages"].get(self._stage_key(stage_id, difficulty), {}))

    def record_stage_result(
        self,
        stage_id: str,
        difficulty: str,
        completed: bool,
        medals: list[str],
        score: int,
    ) -> None:
        key = self._stage_key(stage_id, difficulty)
        existing = self.data["stages"].get(key, {})
        medal_set = sorted(set(existing.get("medals", [])) | set(medals))
        self.data["stages"][key] = {
            "completed": bool(completed or existing.get("completed")),
            "best_score": max(int(score), int(existing.get("best_score", 0))),
            "medals": medal_set,
        }
        all_medals = set()
        for progress in self.data["stages"].values():
            all_medals.update(progress.get("medals", []))
        self.data["total_medals"] = len(all_medals)
        self._unlock_ships_from_parts()

    def _unlock_ships_from_parts(self) -> None:
        unlocked = self.data["ships"]["unlocked"]
        parts = self.data["ships"]["parts"]
        for ship_id, ship in self.loader.load("ships.json")["ships"].items():
            needed = ship.get("unlock_condition", {}).get("ship_parts_required", 0)
            if needed <= parts.get(ship_id, 0) and ship_id not in unlocked:
                unlocked.append(ship_id)

    def is_difficulty_unlocked(self, stage_id: str, difficulty: str) -> bool:
        if difficulty == "normal":
            return True
        if difficulty == "hard":
            return bool(self.get_stage_progress(stage_id, "normal").get("completed"))
        if difficulty == "insane":
            hard = self.get_stage_progress(stage_id, "hard")
            return bool(hard.get("completed")) and len(hard.get("medals", [])) >= 2
        return False
