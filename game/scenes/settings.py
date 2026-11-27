"""Настройки игры: полный экран, масштаб, выбор первого бойца перед боем."""
from game.scenes.base import Scene
from game.ui.widgets import INK, Menu, panel, text


class SettingsScene(Scene):
    transparent = True

    def __init__(self, app):
        super().__init__(app)
        self.menu = Menu([""] * 4)

    def _items(self):
        a, st = self.app, self.app.state
        yn = lambda v: "да" if v else "нет"
        return [f"Полный экран (F11): {yn(getattr(a, 'fullscreen', False))}",
                f"Масштаб (F10): {'целый, чёткий' if getattr(a, 'integer_scale', True) else 'по размеру окна'}",
                f"Выбор первого бойца перед боем: {yn(st.flags.get('ask_lead', True))}",
                "Назад"]

    def handle(self, a):
        r = self.menu.handle(a)
        if r == "back":
            self.app.pop()
        elif r == "ok":
            i, app = self.menu.i, self.app
            if i == 0:
                app.toggle_fullscreen()
            elif i == 1:
                app.integer_scale = not getattr(app, "integer_scale", True)
            elif i == 2:
                app.state.flags["ask_lead"] = not app.state.flags.get("ask_lead", True)
            else:
                app.pop()

    def draw(self, surf):
        panel(surf, (50, 80, 380, 150))
        text(surf, "Настройки", 66, 88, 18, INK, True)
        self.menu.items = self._items()
        self.menu.draw(surf, 66, 120, row_h=28, size=15)
        text(surf, "Z - переключить   X - назад", 66, 208, 11)
