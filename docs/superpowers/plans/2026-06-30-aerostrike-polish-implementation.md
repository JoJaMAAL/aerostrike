# AeroStrike Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make AeroStrike run again and upgrade the first playable pass with stronger Sky Force-inspired visuals, procedural audio, HUD polish, and Ubuntu-friendly setup docs.

**Architecture:** Keep the existing Python/Pygame game and JSON data model. Add the missing save/profile package first, then isolate new polish into small helper modules so gameplay files do not become unmaintainable. Preserve headless test support with dummy SDL drivers.

**Tech Stack:** Python 3.8+, Pygame 2.5+, built-in `json`, `dataclasses`, `pathlib`, local HTML/JS launcher.

---

## File Structure

- Create `game/save/__init__.py`: package marker and save exports.
- Create `game/save/profile_data.py`: profile defaults, upgrade math, effective stats, difficulty unlocks, stage results.
- Create `game/save/save_system.py`: safe load/save of `save/profile.json`.
- Create `game/ui/rendering.py`: glow, translucent panel, and small drawing helpers used by gameplay, HUD, and entities.
- Create `game/systems/background_system.py`: themed parallax background renderer.
- Modify `game/core/game_app.py`: keep existing save imports working and initialize sound safely.
- Modify `game/entities/entity.py`: improve projectile rendering with helper glows and trails.
- Modify `game/entities/player_ship.py`: improve ship/shield/flame readability through helpers.
- Modify `game/entities/enemy.py`: add cleaner glow/HP helpers without changing enemy behavior.
- Modify `game/entities/boss.py`: add stronger boss presence and phase visual cues.
- Modify `game/systems/effects_system.py`: add shockwaves, screen flashes, sparks, smoke, and richer floating text.
- Modify `game/systems/level_controller.py`: delegate backgrounds to `ThemedBackground`.
- Modify `game/systems/pickup_system.py`: emit pickup-specific events for sound/feedback.
- Modify `game/systems/weapon_system.py`: preserve weapon behavior and improve projectile metadata for visuals.
- Modify `game/scenes/gameplay_scene.py`: wire new effects and sounds into gameplay events.
- Modify `game/ui/hud.py`: compact HUD and boss bar polish.
- Modify `game/sounds.py`: multi-channel procedural SFX and safer music switching.
- Modify `launcher/script.js`: remove duplicate `setupKeyboard` and keep launcher behavior.
- Modify `README.md`: Windows and Ubuntu setup, direct run, launcher run, troubleshooting.
- Modify `test_game.py`: add save/profile coverage.
- Modify `test_gameplay_sim.py`: keep headless draw simulation.

---

### Task 1: Restore Save/Profile Baseline

**Files:**
- Create: `game/save/__init__.py`
- Create: `game/save/profile_data.py`
- Create: `game/save/save_system.py`
- Modify: `test_game.py`

- [ ] **Step 1: Add failing profile defaults test**

Add this test to `test_game.py` after `test_profile_upgrades`:

```python
def test_profile_defaults_and_stage_result() -> None:
    from game.save.profile_data import ProfileData

    profile = ProfileData()
    assert profile.stars >= 500
    assert profile.data["ships"]["selected"] == "raptor"
    assert profile.data["consumables"]["bomb"] == 0
    assert profile.get_stage_progress("stage_01", "normal") == {}

    profile.record_stage_result("stage_01", "normal", True, ["kills_100", "no_damage"], 125)
    progress = profile.get_stage_progress("stage_01", "normal")
    assert progress["completed"] is True
    assert progress["best_score"] == 125
    assert sorted(progress["medals"]) == ["kills_100", "no_damage"]
    assert profile.data["total_medals"] >= 2
```

Also call it in the `if __name__ == "__main__":` block directly after `test_profile_upgrades()`.

- [ ] **Step 2: Run the test to verify current failure**

Run:

```bash
python test_game.py
```

Expected: FAIL with `ModuleNotFoundError: No module named 'game.save'`.

- [ ] **Step 3: Create save package**

Create `game/save/__init__.py`:

```python
"""Save/profile package for AeroStrike."""

from game.save.profile_data import EffectivePlayerStats, ProfileData
from game.save.save_system import SaveSystem

__all__ = ["EffectivePlayerStats", "ProfileData", "SaveSystem"]
```

- [ ] **Step 4: Implement profile data**

Create `game/save/profile_data.py` with:

```python
"""Profile data, upgrades, unlocks, and computed player stats."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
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
        self.data.setdefault("consumables", {"laser": 0, "shield": 0, "bomb": 0})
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
```

- [ ] **Step 5: Implement save system**

Create `game/save/save_system.py`:

```python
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
```

- [ ] **Step 6: Run baseline tests**

Run:

```bash
python test_game.py
python test_gameplay_sim.py
```

Expected: both commands complete without tracebacks.

- [ ] **Step 7: Commit save/profile restore**

```bash
git add game/save test_game.py
git commit -m "Restore save profile system"
```

---

### Task 2: Add Rendering Helpers And Richer Effects

**Files:**
- Create: `game/ui/rendering.py`
- Modify: `game/systems/effects_system.py`
- Modify: `game/entities/entity.py`

- [ ] **Step 1: Add rendering helper module**

Create `game/ui/rendering.py`:

```python
"""Small drawing helpers for procedural Pygame polish."""

from __future__ import annotations

import pygame


def clamp_color(color: tuple[int, int, int], boost: int = 0) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c) + boost)) for c in color[:3])


def draw_glow_circle(
    surface: pygame.Surface,
    color: tuple[int, int, int],
    center: tuple[int, int],
    radius: int,
    alpha: int = 90,
    rings: int = 3,
) -> None:
    if radius <= 0:
        return
    for i in range(rings, 0, -1):
        r = radius + i * 5
        glow = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        a = max(8, int(alpha / (i + 0.4)))
        pygame.draw.circle(glow, (*color[:3], a), (r + 1, r + 1), r)
        surface.blit(glow, (center[0] - r - 1, center[1] - r - 1), special_flags=pygame.BLEND_PREMULTIPLIED)


def draw_streak(
    surface: pygame.Surface,
    color: tuple[int, int, int],
    start: tuple[int, int],
    end: tuple[int, int],
    width: int,
    alpha: int = 130,
) -> None:
    layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.draw.line(layer, (*color[:3], alpha), start, end, width)
    surface.blit(layer, (0, 0), special_flags=pygame.BLEND_PREMULTIPLIED)


def draw_panel(surface: pygame.Surface, rect: pygame.Rect, fill=(5, 10, 18), border=(64, 196, 255), alpha: int = 150) -> None:
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*fill, alpha), panel.get_rect(), border_radius=4)
    pygame.draw.rect(panel, (*border, min(210, alpha + 40)), panel.get_rect(), 1, border_radius=4)
    surface.blit(panel, rect.topleft)
```

- [ ] **Step 2: Extend effects with shockwaves and flashes**

Modify `Particle` and `EffectsSystem` in `game/systems/effects_system.py` to add shockwaves:

```python
class Shockwave:
    __slots__ = ("x", "y", "radius", "max_radius", "life", "max_life", "color")

    def __init__(self, x, y, max_radius, life, color):
        self.x = x
        self.y = y
        self.radius = 4
        self.max_radius = max_radius
        self.life = self.max_life = life
        self.color = color
```

Add `self.shockwaves: list[Shockwave] = []` and `self.flash_alpha = 0` in `EffectsSystem.__init__`.

In `add_explosion`, append:

```python
self.shockwaves.append(Shockwave(x, y, 42 + count, 0.34, (255, 220, 140)))
self.flash_alpha = max(self.flash_alpha, 42)
```

In `update`, decay shockwaves and flash:

```python
for wave in self.shockwaves:
    wave.life -= dt
    wave.radius = wave.max_radius * (1 - max(0.0, wave.life / wave.max_life))
self.shockwaves = [w for w in self.shockwaves if w.life > 0]
self.flash_alpha = max(0, self.flash_alpha - int(240 * dt))
```

In `draw`, render shockwaves and flash after particles:

```python
from game.ui.rendering import draw_glow_circle

for wave in self.shockwaves:
    ratio = max(0.0, wave.life / wave.max_life)
    alpha = int(130 * ratio)
    draw_glow_circle(surface, wave.color, (int(wave.x), int(wave.y)), int(wave.radius), alpha, 1)
    pygame.draw.circle(surface, wave.color, (int(wave.x), int(wave.y)), int(wave.radius), 1)
if self.flash_alpha > 0:
    flash = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    flash.fill((255, 245, 210, min(70, self.flash_alpha)))
    surface.blit(flash, (0, 0))
```

- [ ] **Step 3: Upgrade projectile visuals**

In `game/entities/entity.py`, import helpers:

```python
from game.ui.rendering import draw_glow_circle, draw_streak
```

In `Projectile.draw`, for player projectiles replace the current glow block with:

```python
tail = max(9, int(abs(self.velocity.y) * 0.035))
draw_streak(surface, glow, (px, py + tail), (px, py - 4), max(2, r), 150)
draw_glow_circle(surface, glow, (px, py), r + 3, 90, 2)
pygame.draw.circle(surface, c, (px, py), r)
pygame.draw.circle(surface, (255, 255, 245), (px, py - 1), max(1, r - 2))
```

For enemy projectiles replace the current small bullet branch with:

```python
draw_glow_circle(surface, c, (px, py), r + 3, 75, 2)
pygame.draw.circle(surface, (255, 190, 110), (px, py), r + 1)
pygame.draw.circle(surface, c, (px, py), r)
pygame.draw.circle(surface, (255, 255, 220), (px, py), max(1, r - 2))
```

- [ ] **Step 4: Run smoke tests**

Run:

```bash
python test_game.py
python test_gameplay_sim.py
```

Expected: both pass.

- [ ] **Step 5: Commit rendering/effects foundation**

```bash
git add game/ui/rendering.py game/systems/effects_system.py game/entities/entity.py
git commit -m "Add procedural rendering polish helpers"
```

---

### Task 3: Replace Background Drawing With Themed Parallax

**Files:**
- Create: `game/systems/background_system.py`
- Modify: `game/systems/level_controller.py`

- [ ] **Step 1: Create background renderer**

Create `game/systems/background_system.py`:

```python
"""Themed parallax background renderer."""

from __future__ import annotations

import math

import pygame

from game.ui.rendering import draw_glow_circle


class ThemedBackground:
    def __init__(self, stage: dict) -> None:
        self.stage = stage
        self.theme = stage.get("theme", "coast")
        self.base = tuple(stage.get("background_color", [20, 40, 70]))

    def draw(self, surface: pygame.Surface, offset_y: float) -> None:
        w, h = surface.get_size()
        self._draw_gradient(surface, w, h)
        self._draw_far_particles(surface, w, h, offset_y)
        ground_y = int(h * 0.62)
        if self.theme == "city":
            self._draw_city(surface, w, h, ground_y, offset_y)
        elif self.theme == "space":
            self._draw_space(surface, w, h, offset_y)
        elif self.theme == "water":
            self._draw_water(surface, w, h, ground_y, offset_y)
        elif self.theme == "asteroid":
            self._draw_asteroid(surface, w, h, ground_y, offset_y)
        elif self.theme == "sun":
            self._draw_sun(surface, w, h, ground_y, offset_y)
        elif self.theme == "gun":
            self._draw_gun_field(surface, w, h, ground_y, offset_y)
        else:
            self._draw_coast(surface, w, h, ground_y, offset_y)
        self._draw_vignette(surface, w, h)

    def _draw_gradient(self, surface, w, h) -> None:
        r0, g0, b0 = self.base
        for y in range(h):
            t = y / h
            color = (int(r0 * (0.45 + t * 0.55)), int(g0 * (0.45 + t * 0.5)), int(b0 * (0.55 + t * 0.45)))
            pygame.draw.line(surface, color, (0, y), (w, y))

    def _draw_far_particles(self, surface, w, h, offset) -> None:
        color = (180, 215, 255) if self.theme != "sun" else (255, 220, 130)
        for i in range(42):
            x = (i * 73 + int(offset * 0.13)) % w
            y = (i * 41 + int(offset * (0.18 + (i % 4) * 0.03))) % h
            radius = 1 if i % 7 else 2
            pygame.draw.circle(surface, color, (x, y), radius)

    def _draw_city(self, surface, w, h, gy, offset) -> None:
        pygame.draw.rect(surface, (16, 15, 24), (0, gy, w, h - gy))
        for layer, speed, shade in ((0, 0.35, (24, 25, 38)), (1, 0.72, (31, 31, 45)), (2, 1.05, (38, 36, 48))):
            off = int(offset * speed) % 92
            for i in range(-1, 8):
                bw = 38 + ((i + layer) % 4) * 8
                bh = 70 + ((i * 29 + layer * 37) % 130)
                x = i * 72 - off + layer * 19
                pygame.draw.rect(surface, shade, (x, gy - bh, bw, bh))
                if layer == 2:
                    for yy in range(gy - bh + 12, gy - 8, 16):
                        pygame.draw.rect(surface, (255, 190, 85), (x + 8, yy, 4, 3))

    def _draw_space(self, surface, w, h, offset) -> None:
        draw_glow_circle(surface, (80, 110, 220), (int(w * 0.75), int(h * 0.22)), 58, 35, 4)
        for i in range(8):
            x = (i * 97 + int(offset * 0.45)) % w
            y = 80 + (i * 47) % 420
            pygame.draw.line(surface, (145, 180, 255), (x - 20, y - 3), (x + 8, y + 1), 1)

    def _draw_water(self, surface, w, h, gy, offset) -> None:
        pygame.draw.rect(surface, (8, 34, 66), (0, gy, w, h - gy))
        for k in range(9):
            y = gy + k * 12
            for x in range(0, w, 8):
                wave = math.sin((x + offset * 0.9 + k * 18) * 0.045) * 4
                pygame.draw.circle(surface, (30, 95, 125), (x, int(y + wave)), 2)

    def _draw_asteroid(self, surface, w, h, gy, offset) -> None:
        pygame.draw.rect(surface, (26, 25, 30), (0, gy, w, h - gy))
        for i in range(12):
            x = (i * 59 + int(offset * 0.85)) % (w + 40) - 20
            y = gy - 80 + (i * 31) % 180
            s = 9 + (i % 5) * 5
            pygame.draw.ellipse(surface, (76, 68, 58), (x, y, s + 6, s))
            pygame.draw.ellipse(surface, (39, 36, 34), (x + 3, y + 3, s, max(3, s - 5)))

    def _draw_sun(self, surface, w, h, gy, offset) -> None:
        pygame.draw.rect(surface, (74, 22, 8), (0, gy, w, h - gy))
        for i in range(6):
            y = gy - 70 + i * 24
            pygame.draw.ellipse(surface, (210, 75, 22), (-40, y, w + 80, 42))
        for i in range(18):
            x = (i * 37 + int(offset * 1.4)) % w
            y = gy - 30 + (i * 17) % 140
            draw_glow_circle(surface, (255, 185, 70), (x, y), 4, 50, 2)

    def _draw_gun_field(self, surface, w, h, gy, offset) -> None:
        pygame.draw.rect(surface, (34, 37, 43), (0, gy, w, h - gy))
        off = int(offset) % 88
        for i in range(-1, 7):
            x = i * 84 - off
            pygame.draw.rect(surface, (54, 58, 67), (x, gy - 28, 42, 36))
            pygame.draw.rect(surface, (86, 88, 92), (x + 8, gy - 48, 5, 20))
            pygame.draw.rect(surface, (86, 88, 92), (x + 28, gy - 48, 5, 20))
            draw_glow_circle(surface, (255, 90, 45), (x + 21, gy - 14), 4, 55, 2)

    def _draw_coast(self, surface, w, h, gy, offset) -> None:
        pygame.draw.rect(surface, (14, 48, 62), (0, gy, w, h - gy))
        for k in range(7):
            y = gy + 6 + k * 10
            for x in range(0, w, 6):
                wave = math.sin((x + offset + k * 33) * 0.04) * 3
                pygame.draw.circle(surface, (38, 92, 104), (x, int(y + wave)), 1)
        off = int(offset * 0.8) % 74
        for i in range(-1, 8):
            x = i * 74 - off
            pygame.draw.rect(surface, (38, 58, 52), (x, gy - 18, 34, 24))
            pygame.draw.line(surface, (20, 30, 28), (x + 5, gy - 12), (x + 27, gy - 5), 1)

    def _draw_vignette(self, surface, w, h) -> None:
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(shade, (0, 0, 0, 45), (0, 0, w, h), border_radius=0)
        pygame.draw.rect(shade, (0, 0, 0, 0), (18, 20, w - 36, h - 40), border_radius=18)
        surface.blit(shade, (0, 0))
```

- [ ] **Step 2: Delegate level background drawing**

In `game/systems/level_controller.py`, import:

```python
from game.systems.background_system import ThemedBackground
```

In `__init__`, add:

```python
self.background = ThemedBackground(self.stage)
```

Replace `draw_background` body with:

```python
def draw_background(self, surface, offset_y: float) -> None:
    self.background.draw(surface, offset_y)
```

- [ ] **Step 3: Run gameplay simulation**

Run:

```bash
python test_gameplay_sim.py
```

Expected: PASS and no draw exceptions.

- [ ] **Step 4: Commit parallax backgrounds**

```bash
git add game/systems/background_system.py game/systems/level_controller.py
git commit -m "Add themed parallax backgrounds"
```

---

### Task 4: Improve Gameplay Feedback And Sounds

**Files:**
- Modify: `game/sounds.py`
- Modify: `game/systems/pickup_system.py`
- Modify: `game/scenes/gameplay_scene.py`
- Modify: `game/systems/weapon_system.py`

- [ ] **Step 1: Add pickup events**

In `PickupSystem.apply_pickup`, after each pickup branch emits its gameplay effect, emit:

```python
self.events.emit("pickup_collected", pickup_type=ptype, value=pickup.value, position=(pickup.position.x, pickup.position.y))
```

For `weapon_upgrade` and `power_core`, also emit:

```python
self.events.emit("powerup_collected", pickup_type=ptype, position=(pickup.position.x, pickup.position.y))
```

- [ ] **Step 2: Upgrade SoundManager interface**

In `game/sounds.py`, add sound attributes:

```python
self.pickup = None
self.powerup = None
self.warning = None
self.shield = None
self.boss_explode = None
self.missile = None
```

In `_build`, add:

```python
pygame.mixer.set_num_channels(16)
self.pickup = _tone(1320, 0.07, volume=0.28, wave="sine")
self.powerup = _tone(660, 0.16, volume=0.38, wave="saw", decay=True)
self.warning = _tone(320, 0.18, volume=0.35, wave="square", decay=False)
self.shield = _tone(520, 0.2, volume=0.32, wave="sine", decay=True)
self.boss_explode = _explosion(0.95, volume=0.9)
self.missile = _tone(220, 0.08, volume=0.25, wave="saw")
```

Add methods:

```python
def play_pickup(self) -> None:
    if self.enabled and self.pickup:
        self.pickup.play()

def play_powerup(self) -> None:
    if self.enabled and self.powerup:
        self.powerup.play()

def play_warning(self) -> None:
    if self.enabled and self.warning:
        self.warning.play()

def play_shield(self) -> None:
    if self.enabled and self.shield:
        self.shield.play()

def play_boss_explode(self) -> None:
    if self.enabled and self.boss_explode:
        self.boss_explode.play()

def play_missile(self) -> None:
    if self.enabled and self.missile:
        self.missile.play()
```

- [ ] **Step 3: Wire events in gameplay scene**

In `GameplayScene.__init__`, subscribe:

```python
self.events.subscribe("pickup_collected", self._on_pickup_collected)
self.events.subscribe("powerup_collected", self._on_powerup_collected)
```

Add handlers:

```python
def _on_pickup_collected(self, pickup_type: str = "", **_) -> None:
    if self.app.sound:
        if pickup_type in ("shield", "laser", "bomb"):
            self.app.sound.play_shield()
        else:
            self.app.sound.play_pickup()

def _on_powerup_collected(self, **_) -> None:
    if self.app.sound:
        self.app.sound.play_powerup()
```

In `_on_boss_defeated`, call `play_boss_explode()` if present:

```python
if self.app.sound and hasattr(self.app.sound, "play_boss_explode"):
    self.app.sound.play_boss_explode()
```

- [ ] **Step 4: Add boss warning cue**

In `GameplayScene.update`, before boss spawn becomes active, track a warning flag:

```python
if self.level and self.level.boss and self.level.boss.active and not getattr(self.level.boss, "warning_played", False):
    self.level.boss.warning_played = True
    if self.app.sound and hasattr(self.app.sound, "play_warning"):
        self.app.sound.play_warning()
```

- [ ] **Step 5: Run tests**

Run:

```bash
python test_game.py
python test_gameplay_sim.py
```

Expected: both pass with dummy audio.

- [ ] **Step 6: Commit feedback/audio**

```bash
git add game/sounds.py game/systems/pickup_system.py game/scenes/gameplay_scene.py game/systems/weapon_system.py
git commit -m "Improve gameplay feedback and procedural sound"
```

---

### Task 5: Polish HUD, Launcher, And Docs

**Files:**
- Modify: `game/ui/hud.py`
- Modify: `game/scenes/gameplay_scene.py`
- Modify: `launcher/script.js`
- Modify: `README.md`

- [ ] **Step 1: Improve HUD layout**

In `game/ui/hud.py`, import `draw_panel`:

```python
from game.ui.rendering import draw_panel
```

Replace the top HUD bar drawing with:

```python
draw_panel(surface, pygame.Rect(8, 8, SCREEN_WIDTH - 16, 42), fill=(4, 9, 18), border=(44, 145, 220), alpha=165)
surface.blit(self.font.render(f"{stars:06d}", True, COLORS["pickup_star"]), (18, 18))
surface.blit(self.small_font.render(f"{int(elapsed):03d}s", True, COLORS["text_dim"]), (120, 21))
```

For boss bar, draw near top instead of bottom:

```python
by = 58
pygame.draw.rect(surface, (16, 18, 30), (bx, by, bw, 14), border_radius=5)
pygame.draw.rect(surface, COLORS["boss"], (bx, by, int(bw * boss_hp_ratio), 14), border_radius=5)
surface.blit(self.small_font.render(boss_name.upper(), True, COLORS["text"]), (bx, by + 16))
```

- [ ] **Step 2: Remove bottom gameplay help text**

In `GameplayScene.draw`, remove the final two lines that render:

```python
controls = self.hud.small_font.render("Arrows/WASD: move | SPACE: shoot | B: bomb | L: laser | H: shield | ESC: pause", True, (140, 160, 190))
surface.blit(controls, (10, SCREEN_HEIGHT - 24))
```

- [ ] **Step 3: Remove duplicate launcher keyboard function**

In `launcher/script.js`, keep the second `setupKeyboard()` implementation and remove the first duplicate function block that starts with:

```javascript
function setupKeyboard() {
  document.addEventListener('keydown', (e) => {
```

and contains:

```javascript
if (e.key === 'Enter') {
  launchMission();
}
```

- [ ] **Step 4: Update README setup**

In `README.md`, replace the requirements section with:

```markdown
## Requirements

- Python 3.8+
- Pygame (`pip install -r requirements.txt`)

### Ubuntu Setup

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

### Windows Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

The native game does not require browser CDNs. The optional web launcher uses CDN-hosted fonts/icons for its page styling.
```

- [ ] **Step 5: Run tests and inspect status**

Run:

```bash
python test_game.py
python test_gameplay_sim.py
git status --short
```

Expected: tests pass and only intended files are modified.

- [ ] **Step 6: Commit HUD/launcher/docs**

```bash
git add game/ui/hud.py game/scenes/gameplay_scene.py launcher/script.js README.md
git commit -m "Polish HUD launcher and setup docs"
```

---

### Task 6: Final Verification

**Files:**
- Read: `git status --short`
- Read: recent commits

- [ ] **Step 1: Run all Python checks**

Run:

```bash
python test_game.py
python test_gameplay_sim.py
```

Expected: both pass.

- [ ] **Step 2: Run launcher tests when dependencies exist**

Run:

```bash
npm test
```

from `launcher/`.

Expected if dependencies exist: Playwright tests pass. If `node_modules` is absent and network install is not available, record that launcher test execution was skipped because dependencies were missing.

- [ ] **Step 3: Review git history**

Run:

```bash
git log --oneline -5
git status --short
```

Expected: clean working tree after commits, with recent commits for spec, save/profile, rendering/backgrounds/audio, HUD/launcher/docs.

- [ ] **Step 4: Summarize outcome**

Report:

- What changed.
- Which commands passed.
- Any skipped launcher checks.
- How Jannik can run it on Ubuntu.
