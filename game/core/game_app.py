"""Main application loop."""

from __future__ import annotations

import pygame

from game.config import FPS, GAME_TITLE, SCREEN_HEIGHT, SCREEN_WIDTH
from game.core.data_loader import DataLoader
from game.core.scene_manager import SceneManager
from game.save.profile_data import ProfileData
from game.save.save_system import SaveSystem


class GameApp:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(GAME_TITLE)
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.loader = DataLoader()
        self.save_system = SaveSystem()
        self.profile = self.save_system.load_profile()
        self.scene_manager = SceneManager(self)
        self.mission_context: dict = {}

        # Sound (procedural SFX + music, safe if no device)
        self.sound = None
        try:
            from game.sounds import SoundManager
            self.sound = SoundManager()
        except Exception:
            self.sound = None

    def set_mission(self, stage_id: str, difficulty: str) -> None:
        self.mission_context = {"stage_id": stage_id, "difficulty": difficulty}

    def save(self) -> None:
        self.save_system.save_profile(self.profile)

    def run(self) -> None:
        from game.scenes.boot_scene import BootScene

        self.scene_manager.switch(BootScene(self))
        while self.running:
            raw_dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                self.scene_manager.handle_event(event)
            self.scene_manager.update(raw_dt)
            self.scene_manager.draw(self.screen)
            pygame.display.flip()
        self.save()
        pygame.quit()