"""Stage and difficulty selection."""

import pygame

from game.core.scene_manager import Scene
from game.scenes.base_ui import MenuUIMixin


class StageSelectScene(MenuUIMixin, Scene):
    DIFFICULTIES = ["normal", "hard", "insane"]

    def __init__(self, app) -> None:
        super().__init__(app)
        self._init_ui()
        self.stages = app.loader.list_stages()
        self.stage_index = 0
        self.diff_index = 0
        self.menu_items = [
            ("Start Mission", self._start),
            ("Back", self._back),
        ]

    def _back(self) -> None:
        from game.scenes.main_menu_scene import MainMenuScene

        self.app.scene_manager.switch(MainMenuScene(self.app))

    def _start(self) -> None:
        stage_id = self.stages[self.stage_index]
        diff = self.DIFFICULTIES[self.diff_index]
        if not self.app.profile.is_difficulty_unlocked(stage_id, diff):
            return
        self.app.set_mission(stage_id, diff)
        from game.scenes.gameplay_scene import GameplayScene

        self.app.scene_manager.switch(GameplayScene(self.app))

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.stage_index = (self.stage_index - 1) % len(self.stages)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.stage_index = (self.stage_index + 1) % len(self.stages)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.diff_index = (self.diff_index - 1) % len(self.DIFFICULTIES)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.diff_index = (self.diff_index + 1) % len(self.DIFFICULTIES)
        self.handle_menu_input(event)

    def draw(self, surface) -> None:
        self._draw_header(surface, "Stage Select")
        stage_id = self.stages[self.stage_index]
        level = self.app.loader.load_level(stage_id)
        diff = self.DIFFICULTIES[self.diff_index]
        unlocked = self.app.profile.is_difficulty_unlocked(stage_id, diff)
        progress = self.app.profile.get_stage_progress(stage_id, diff)
        medals = progress.get("medals", [])
        y = 160
        surface.blit(self.font.render(f"Stage: {level['name']}", True, (200, 220, 255)), (40, y))
        y += 36
        surface.blit(self.font.render(f"Difficulty: {diff.upper()}", True, (255, 180, 80)), (40, y))
        y += 36
        lock_color = (255, 80, 80) if not unlocked else (80, 220, 140)
        lock_txt = "LOCKED" if not unlocked else ("COMPLETED" if progress.get("completed") else "READY")
        surface.blit(self.small_font.render(f"Status: {lock_txt}", True, lock_color), (40, y))
        y += 30
        surface.blit(self.small_font.render(f"Medals: {', '.join(medals) or 'none'}", True, (160, 180, 200)), (40, y))
        y += 30
        rules = self.app.loader.get_progression_rules()["medals"]
        for rule in rules:
            earned = rule["id"] in medals
            color = (255, 220, 80) if earned else (100, 110, 130)
            surface.blit(
                self.small_font.render(
                    f"{'[*]' if earned else '[ ]'} {rule['name']}: {rule['description']}",
                    True,
                    color,
                ),
                (40, y),
            )
            y += 20
        self._draw_menu(surface, 580)
        surface.blit(
            self.small_font.render("Left/Right: stage | Up/Down: difficulty", True, (120, 140, 170)),
            (40, 740),
        )