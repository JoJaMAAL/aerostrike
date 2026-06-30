"""Scene stack management."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game.core.game_app import GameApp


class Scene:
    def __init__(self, app: GameApp) -> None:
        self.app = app

    def enter(self) -> None:
        pass

    def exit(self) -> None:
        pass

    def handle_event(self, event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface) -> None:
        pass


class SceneManager:
    def __init__(self, app: GameApp) -> None:
        self.app = app
        self.current: Scene | None = None
        self._pending: Scene | None = None

    def switch(self, scene: Scene) -> None:
        self._pending = scene

    def update(self, dt: float) -> None:
        if self._pending:
            if self.current:
                self.current.exit()
            self.current = self._pending
            self._pending = None
            self.current.enter()
        if self.current:
            self.current.update(dt)

    def draw(self, surface) -> None:
        if self.current:
            self.current.draw(surface)

    def handle_event(self, event) -> None:
        if self.current:
            self.current.handle_event(event)