"""Mission result screen."""

import pygame

from game.core.scene_manager import Scene
from game.scenes.base_ui import MenuUIMixin


class ResultScene(MenuUIMixin, Scene):
    def __init__(self, app, result_data: dict) -> None:
        super().__init__(app)
        self._init_ui()
        self.result = result_data
        self._apply_results()
        success = result_data.get("success", False)
        title = "Mission Complete!" if success else "Mission Failed"
        self.subtitle = title
        self.menu_items = [
            ("Retry", self._retry),
            ("Hangar", self._hangar),
            ("Stage Select", self._stage_select),
            ("Main Menu", self._menu),
        ]

    def _apply_results(self) -> None:
        r = self.result
        if r.get("success"):
            self.app.profile.record_stage_result(
                r["stage_id"],
                r["difficulty"],
                completed=True,
                medals=r.get("medals", []),
                stars_earned=r.get("stars_earned", 0),
                ship_parts=r.get("ship_parts"),
                card_id=r.get("card_id"),
            )
        else:
            self.app.profile.data["cards"]["pending"] = None
        timed = self.app.profile.data["cards"].get("timed_active")
        if timed and self.result.get("success"):
            timed["missions_left"] = timed.get("missions_left", 1) - 1
            if timed["missions_left"] <= 0:
                self.app.profile.data["cards"]["timed_active"] = None
        self.app.save()

    def _retry(self) -> None:
        from game.scenes.gameplay_scene import GameplayScene

        self.app.scene_manager.switch(GameplayScene(self.app))

    def _hangar(self) -> None:
        from game.scenes.hangar_scene import HangarScene

        self.app.scene_manager.switch(HangarScene(self.app))

    def _stage_select(self) -> None:
        from game.scenes.stage_select_scene import StageSelectScene

        self.app.scene_manager.switch(StageSelectScene(self.app))

    def _menu(self) -> None:
        from game.scenes.main_menu_scene import MainMenuScene

        self.app.scene_manager.switch(MainMenuScene(self.app))

    def handle_event(self, event) -> None:
        self.handle_menu_input(event)

    def draw(self, surface) -> None:
        self._draw_header(surface, "Results")
        y = 150
        color = (80, 220, 140) if self.result.get("success") else (255, 90, 90)
        surface.blit(self.font.render(self.subtitle, True, color), (40, y))
        y += 40
        surface.blit(
            self.font.render(f"Stars earned: {self.result.get('stars_earned', 0)}", True, (255, 220, 80)),
            (40, y),
        )
        y += 36
        medals = self.result.get("medals", [])
        surface.blit(self.small_font.render(f"Medals: {', '.join(medals) or 'none'}", True, (200, 220, 255)), (40, y))
        y += 28
        if self.result.get("card_id"):
            card = self.app.loader.get_card(self.result["card_id"])
            name = card["name"] if card else self.result["card_id"]
            surface.blit(self.small_font.render(f"Card acquired: {name}", True, (255, 180, 255)), (40, y))
            y += 24
        parts = self.result.get("ship_parts", {})
        if parts:
            surface.blit(self.small_font.render(f"Ship parts: {parts}", True, (180, 200, 255)), (40, y))
            y += 24
        for line in self.result.get("objective_lines", []):
            surface.blit(self.small_font.render(line, True, (140, 160, 190)), (40, y))
            y += 20
        self._draw_menu(surface, 520)