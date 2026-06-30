"""Load assets and transition to main menu."""

import pygame

from game.core.scene_manager import Scene


class BootScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        self.timer = 0.0
        self.font = pygame.font.SysFont("dejavusans", 28)

    def enter(self) -> None:
        self.timer = 0.0
        self.app.loader.load("upgrades.json")
        self.app.loader.load("weapons.json")

    def update(self, dt: float) -> None:
        self.timer += dt
        if self.timer >= 0.5:
            if self.app.mission_context.get("stage_id"):
                from game.scenes.gameplay_scene import GameplayScene
                self.app.scene_manager.switch(GameplayScene(self.app))
            else:
                from game.scenes.main_menu_scene import MainMenuScene
                self.app.scene_manager.switch(MainMenuScene(self.app))

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((12, 18, 32))
        txt = self.font.render("AeroStrike", True, (64, 196, 255))
        surface.blit(txt, (surface.get_width() // 2 - txt.get_width() // 2, 360))
        loading = self.font.render("Loading...", True, (140, 160, 190))
        surface.blit(loading, (surface.get_width() // 2 - loading.get_width() // 2, 420))
        # Logo
        logo_font = pygame.font.SysFont("dejavusans", 14)
        logo = logo_font.render("Designed by Jannik and Grok", True, (64, 196, 255))
        surface.blit(logo, (surface.get_width() // 2 - logo.get_width() // 2, 520))