#!/usr/bin/env python3
"""Simulate gameplay for several seconds headlessly."""

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, ".local-pip"))
sys.path.insert(0, ROOT)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

pygame.init()

from game.core.game_app import GameApp
from game.scenes.gameplay_scene import GameplayScene


def main() -> None:
    app = GameApp()
    app.set_mission("stage_01", "normal")
    scene = GameplayScene(app)
    scene.enter()
    surface = pygame.Surface((480, 800))
    for i in range(600):
        scene.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(240, 600)))
        scene.update(1 / 60)
        scene.draw(surface)
        if scene.result_data or scene.dead:
            break
    assert scene.level is not None
    assert scene.player is not None
    print(f"Sim ended: dead={scene.dead}, complete={bool(scene.result_data)}, elapsed={scene.level.elapsed:.1f}s")
    pygame.quit()


if __name__ == "__main__":
    main()
    print("Gameplay sim OK")