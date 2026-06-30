"""Disk persistence for AeroStrike profiles."""

from __future__ import annotations

import json
from pathlib import Path

from game.config import SAVE_PATH
from game.save.profile_data import ProfileData


class SaveSystem:
    def __init__(self, path: str | Path = SAVE_PATH) -> None:
        root = Path(__file__).resolve().parents[2]
        self.path = Path(path)
        if not self.path.is_absolute():
            self.path = root / self.path

    def load_profile(self) -> ProfileData:
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return ProfileData()
            return ProfileData(data)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return ProfileData()

    def save_profile(self, profile: ProfileData) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(profile.to_dict(), f, indent=2)
        tmp.replace(self.path)
