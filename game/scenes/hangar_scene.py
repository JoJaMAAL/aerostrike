"""Hangar: upgrades, ships, technicians."""

import pygame

from game.core.scene_manager import Scene
from game.scenes.base_ui import MenuUIMixin


class HangarScene(MenuUIMixin, Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        self._init_ui()
        self.mode = "upgrades"
        self.upgrade_index = 0
        self.ship_index = 0
        self.tech_index = 0
        self.upgrades = app.loader.get_upgrade_defs()
        self.ships = list(app.loader.load("ships.json")["ships"].values())
        self.technicians = app.loader.get_technicians()
        self._refresh_menu()

    def _refresh_menu(self) -> None:
        self.menu_items = [
            ("[Upgrades]", lambda: self._set_mode("upgrades")),
            ("[Ships]", lambda: self._set_mode("ships")),
            ("[Technicians]", lambda: self._set_mode("technicians")),
            ("[Consumables]", lambda: self._set_mode("consumables")),
            ("Back to Menu", self._back),
        ]

    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        self.selected = 0

    def _back(self) -> None:
        from game.scenes.main_menu_scene import MainMenuScene

        self.app.save()
        self.app.scene_manager.switch(MainMenuScene(self.app))

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._back()
                return
            if self.mode == "upgrades":
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.upgrade_index = (self.upgrade_index - 1) % len(self.upgrades)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.upgrade_index = (self.upgrade_index + 1) % len(self.upgrades)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._buy_upgrade()
            elif self.mode == "ships":
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.ship_index = (self.ship_index - 1) % len(self.ships)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.ship_index = (self.ship_index + 1) % len(self.ships)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._select_ship()
            elif self.mode == "technicians":
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.tech_index = (self.tech_index - 1) % len(self.technicians)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.tech_index = (self.tech_index + 1) % len(self.technicians)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._select_tech()
            elif self.mode == "consumables":
                if event.key == pygame.K_1:
                    self._buy_consumable("laser", 150)
                elif event.key == pygame.K_2:
                    self._buy_consumable("shield", 120)
                elif event.key == pygame.K_3:
                    self._buy_consumable("bomb", 200)
        self.handle_menu_input(event)

    def _buy_upgrade(self) -> None:
        up = self.upgrades[self.upgrade_index]
        if self.app.profile.purchase_upgrade(up["id"]):
            self.app.save()

    def _select_ship(self) -> None:
        ship = self.ships[self.ship_index]
        if ship["ship_id"] in self.app.profile.data["ships"]["unlocked"]:
            self.app.profile.data["ships"]["selected"] = ship["ship_id"]
            self.app.save()

    def _select_tech(self) -> None:
        tech = self.technicians[self.tech_index]
        total_medals = self.app.profile.data.get("total_medals", 0)
        if tech["id"] in self.app.profile.data["technicians"]["unlocked"]:
            self.app.profile.data["technicians"]["selected"] = tech["id"]
            self.app.save()
        elif total_medals >= tech.get("unlock_medals_required", 99):
            self.app.profile.data["technicians"]["unlocked"].append(tech["id"])
            self.app.profile.data["technicians"]["selected"] = tech["id"]
            self.app.save()

    def _buy_consumable(self, item: str, cost: int) -> None:
        if self.app.profile.stars >= cost:
            self.app.profile.stars -= cost
            self.app.profile.data["consumables"][item] = (
                self.app.profile.data["consumables"].get(item, 0) + 1
            )
            self.app.save()

    def draw(self, surface) -> None:
        self._draw_header(surface, "Hangar")
        self._draw_menu(surface, 150)
        y = 400
        if self.mode == "upgrades":
            for i, up in enumerate(self.upgrades):
                lvl = self.app.profile.get_upgrade_level(up["id"])
                cost = self.app.profile.upgrade_cost(up["id"])
                color = (255, 200, 80) if i == self.upgrade_index else (180, 190, 210)
                cost_txt = "MAX" if cost < 0 else str(cost)
                line = f"{up['name']}: Lv{lvl}/{up['max_level']} - {cost_txt} stars"
                surface.blit(self.small_font.render(line, True, color), (50, y))
                y += 24
        elif self.mode == "ships":
            for i, ship in enumerate(self.ships):
                unlocked = ship["ship_id"] in self.app.profile.data["ships"]["unlocked"]
                selected = ship["ship_id"] == self.app.profile.data["ships"]["selected"]
                parts = self.app.profile.data["ships"]["parts"].get(ship["ship_id"], 0)
                req = ship["unlock_condition"].get("ship_parts_required", 0)
                status = "SELECTED" if selected else ("UNLOCKED" if unlocked else f"Parts {parts}/{req}")
                color = (255, 200, 80) if i == self.ship_index else (180, 190, 210)
                surface.blit(
                    self.small_font.render(f"{ship['name']} - {status}", True, color),
                    (50, y),
                )
                y += 24
        elif self.mode == "technicians":
            for i, tech in enumerate(self.technicians):
                unlocked = tech["id"] in self.app.profile.data["technicians"]["unlocked"]
                selected = tech["id"] == self.app.profile.data["technicians"]["selected"]
                status = "SELECTED" if selected else ("UNLOCKED" if unlocked else "LOCKED")
                color = (255, 200, 80) if i == self.tech_index else (180, 190, 210)
                surface.blit(
                    self.small_font.render(f"{tech['name']} - {status}", True, color),
                    (50, y),
                )
                y += 24
        elif self.mode == "consumables":
            c = self.app.profile.data["consumables"]
            surface.blit(self.small_font.render("1: Buy Laser (150)", True, (200, 210, 230)), (50, y))
            y += 22
            surface.blit(self.small_font.render("2: Buy Shield (120)", True, (200, 210, 230)), (50, y))
            y += 22
            surface.blit(self.small_font.render("3: Buy Bomb (200)", True, (200, 210, 230)), (50, y))
            y += 30
            surface.blit(
                self.small_font.render(
                    f"Owned: Laser {c.get('laser',0)} | Shield {c.get('shield',0)} | Bomb {c.get('bomb',0)}",
                    True,
                    (140, 200, 255),
                ),
                (50, y),
            )
        surface.blit(
            self.small_font.render("Tab modes via menu | ESC back", True, (120, 140, 170)),
            (40, 740),
        )