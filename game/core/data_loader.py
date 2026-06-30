"""Load JSON game data from disk."""

import json
from pathlib import Path
from typing import Any

from game.config import DATA_DIR


class DataLoader:
    def __init__(self, base_path: str | None = None) -> None:
        root = Path(__file__).resolve().parents[2]
        self.base = Path(base_path) if base_path else root / DATA_DIR
        self._cache: dict[str, Any] = {}

    def load(self, filename: str) -> Any:
        if filename not in self._cache:
            path = self.base / filename
            with open(path, encoding="utf-8") as f:
                self._cache[filename] = json.load(f)
        return self._cache[filename]

    def load_level(self, stage_id: str) -> dict:
        return self.load(f"levels/{stage_id}.json")

    def get_upgrade_defs(self) -> list[dict]:
        return self.load("upgrades.json")["upgrades"]

    def get_weapon(self, weapon_id: str) -> dict:
        return self.load("weapons.json")["weapons"][weapon_id]

    def get_enemy(self, enemy_id: str) -> dict:
        return self.load("enemies.json")["enemies"][enemy_id]

    def get_projectile(self, projectile_type: str) -> dict:
        return self.load("projectiles.json")["projectiles"][projectile_type]

    def get_drop_table(self, table_id: str) -> dict:
        return self.load("drop_tables.json")["drop_tables"][table_id]

    def get_path(self, path_id: str) -> dict:
        return self.load("paths.json")["paths"][path_id]

    def get_ship(self, ship_id: str) -> dict:
        return self.load("ships.json")["ships"][ship_id]

    def get_cards(self) -> list[dict]:
        return self.load("cards.json")["cards"]

    def get_card(self, card_id: str) -> dict | None:
        for card in self.get_cards():
            if card["id"] == card_id:
                return card
        return None

    def get_technicians(self) -> list[dict]:
        return self.load("technicians.json")["technicians"]

    def get_progression_rules(self) -> dict:
        return self.load("progression_rules.json")

    def list_stages(self) -> list[str]:
        levels_dir = self.base / "levels"
        return sorted(p.stem for p in levels_dir.glob("*.json"))