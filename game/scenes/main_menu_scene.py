"""Main menu."""

from game.core.scene_manager import Scene
from game.scenes.base_ui import MenuUIMixin


class MainMenuScene(MenuUIMixin, Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        self._init_ui()
        self.subtitle = "Vertical Progression Arcade Shooter"
        self.menu_items = [
            ("Play - Stage Select", self._go_stage_select),
            ("Hangar - Upgrades", self._go_hangar),
            ("Quit", self._quit),
        ]

    def _go_stage_select(self) -> None:
        from game.scenes.stage_select_scene import StageSelectScene

        self.app.scene_manager.switch(StageSelectScene(self.app))

    def _go_hangar(self) -> None:
        from game.scenes.hangar_scene import HangarScene

        self.app.scene_manager.switch(HangarScene(self.app))

    def _quit(self) -> None:
        self.app.save()
        self.app.running = False

    def handle_event(self, event) -> None:
        self.handle_menu_input(event)

    def draw(self, surface) -> None:
        self._draw_header(surface, "AeroStrike")
        self._draw_menu(surface, 220)
        hint = self.small_font.render("Arrow keys / Click to select", True, (120, 140, 170))
        surface.blit(hint, (40, 700))
        logo = self.small_font.render("Designed by Jannik and Grok", True, (64, 196, 255))
        surface.blit(logo, (surface.get_width() // 2 - logo.get_width() // 2, 650))