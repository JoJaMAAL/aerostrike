#!/usr/bin/env python3
"""Headless smoke tests for AeroStrike."""

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, ".local-pip"))
sys.path.insert(0, ROOT)

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def test_imports() -> None:
    from game.core.data_loader import DataLoader
    from game.core.event_bus import EventBus
    from game.save.profile_data import ProfileData
    from game.systems.objective_system import ObjectiveSystem
    from game.entities.enemy import Enemy
    from game.entities.player_ship import PlayerShip

    loader = DataLoader()
    assert loader.get_weapon("main_cannon")
    assert loader.load_level("stage_01")
    assert len(loader.list_stages()) >= 2
    print("imports OK")


def test_profile_upgrades() -> None:
    from game.save.profile_data import ProfileData

    profile = ProfileData()
    start = profile.stars
    assert profile.purchase_upgrade("health")
    assert profile.stars < start
    stats = profile.compute_effective_stats()
    assert stats.max_hp > 85
    print("profile OK")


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
    print("profile defaults OK")


def test_objectives() -> None:
    from game.core.event_bus import EventBus
    from game.systems.objective_system import ObjectiveSystem

    events = EventBus()
    obj = ObjectiveSystem(events, total_stars_placed=5)
    obj.register_enemy_spawn(True)
    obj.register_enemy_spawn(True)
    obj.register_human_spawn()
    events.emit("enemy_destroyed", counts_for_medal=True)
    events.emit("star_collected", amount=5)
    events.emit("human_rescued")
    obj.stage_complete = True
    medals = obj.evaluate_medals()
    assert "kills_100" not in medals  # only 1 of 2 killed
    obj.register_enemy_spawn(False)
    events.emit("enemy_destroyed", counts_for_medal=True)
    medals = obj.evaluate_medals()
    assert "kills_100" in medals
    assert "humans_100" in medals
    assert "stars_100" in medals
    assert "no_damage" in medals
    print("objectives OK")


def test_collision_and_weapons() -> None:
    import pygame

    pygame.init()
    from game.core.data_loader import DataLoader
    from game.core.event_bus import EventBus
    from game.entities.enemy import Enemy
    from game.entities.player_ship import PlayerShip
    from game.save.profile_data import ProfileData
    from game.systems.collision_system import CollisionSystem
    from game.systems.effects_system import EffectsSystem
    from game.systems.weapon_system import WeaponSystem

    loader = DataLoader()
    events = EventBus()
    effects = EffectsSystem()
    weapons = WeaponSystem(loader)
    collision = CollisionSystem(events, effects)
    stats = ProfileData().compute_effective_stats()
    player = PlayerShip(stats)
    enemy = Enemy("scout", 240, 200, "straight_down", loader)
    weapons.fire_weapon(player, "main_cannon")
    assert len(weapons.projectiles) >= 1
    proj = weapons.projectiles[0]
    proj.position = pygame.Vector2(enemy.position)
    proj.damage = 999
    hit = False

    def on_destroy(**kwargs):
        nonlocal hit
        hit = True

    events.subscribe("enemy_destroyed", on_destroy)
    collision.update(player, weapons, [enemy], None, None, [], [])
    assert hit and not enemy.active
    print("combat OK")
    pygame.quit()


def test_rendering_helpers_smoke() -> None:
    import pygame

    pygame.init()
    from game.ui.rendering import draw_glow_circle, draw_panel, draw_streak

    surface = pygame.Surface((96, 96), pygame.SRCALPHA)
    draw_glow_circle(surface, (80, 200, 255), (48, 48), 10)
    draw_streak(surface, (255, 220, 120), (20, 70), (76, 24), 3)
    draw_panel(surface, pygame.Rect(8, 8, 80, 24))
    assert surface.get_bounding_rect().width > 0
    print("rendering helpers OK")
    pygame.quit()


def test_background_renderer_smoke() -> None:
    import pygame

    pygame.init()
    from game.core.data_loader import DataLoader
    from game.systems.background_system import ThemedBackground

    loader = DataLoader()
    surface = pygame.Surface((480, 800))
    for stage_id in ("stage_01", "stage_03", "stage_06"):
        background = ThemedBackground(loader.load_level(stage_id))
        background.draw(surface, 120.0)
    assert surface.get_bounding_rect().width == 480
    print("background renderer OK")
    pygame.quit()


def test_pickup_feedback_events() -> None:
    from game.core.data_loader import DataLoader
    from game.core.event_bus import EventBus
    from game.entities.pickup import Pickup
    from game.entities.player_ship import PlayerShip
    from game.save.profile_data import ProfileData
    from game.systems.pickup_system import PickupSystem

    events = EventBus()
    seen: list[tuple[str, str]] = []
    events.subscribe("pickup_collected", lambda pickup_type="", **_: seen.append(("pickup", pickup_type)))
    events.subscribe("powerup_collected", lambda pickup_type="", **_: seen.append(("powerup", pickup_type)))
    profile = ProfileData()
    player = PlayerShip(profile.compute_effective_stats())
    pickups = PickupSystem(events, DataLoader(), profile)

    pickups.apply_pickup(Pickup("stars", 100, 100, 3), player)
    pickups.apply_pickup(Pickup("weapon_upgrade", 100, 100, 1), player)

    assert ("pickup", "stars") in seen
    assert ("pickup", "weapon_upgrade") in seen
    assert ("powerup", "weapon_upgrade") in seen
    print("pickup feedback events OK")


def test_sound_manager_feedback_methods() -> None:
    from game.sounds import SoundManager

    sound = SoundManager()
    sound.play_pickup()
    sound.play_powerup()
    sound.play_warning()
    sound.play_shield()
    sound.play_boss_explode()
    sound.play_missile()
    sound.stop_music()
    print("sound feedback methods OK")


def test_difficulty_unlock() -> None:
    from game.save.profile_data import ProfileData

    profile = ProfileData()
    assert profile.is_difficulty_unlocked("stage_01", "normal")
    assert not profile.is_difficulty_unlocked("stage_01", "hard")
    profile.record_stage_result("stage_01", "normal", True, ["kills_100"], 100)
    assert profile.is_difficulty_unlocked("stage_01", "hard")
    print("difficulty OK")


def test_headless_app_boot() -> None:
    from game.core.game_app import GameApp
    from game.scenes.boot_scene import BootScene

    app = GameApp()
    app.scene_manager.switch(BootScene(app))
    for _ in range(30):
        app.scene_manager.update(0.05)
    assert app.scene_manager.current is not None
    print("app boot OK")
    app.running = False
    app.save()


if __name__ == "__main__":
    test_imports()
    test_profile_upgrades()
    test_profile_defaults_and_stage_result()
    test_objectives()
    test_collision_and_weapons()
    test_rendering_helpers_smoke()
    test_background_renderer_smoke()
    test_pickup_feedback_events()
    test_sound_manager_feedback_methods()
    test_difficulty_unlock()
    test_headless_app_boot()
    print("\nAll tests passed.")
