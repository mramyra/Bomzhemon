"""Перед боем: выбрать, кто выйдет первым. Вверх/вниз - выбор, Z - в бой, X - как обычно (первый живой в списке)."""
from game.scenes.base import MessageScene, Scene
from game.ui.sprites import creature_sprite
from game.ui.widgets import INK, SHADE, Menu, hp_bar, panel, text
from game.scenes.screens import STATUS_RU, types_row


class LeadSelectScene(Scene):
    transparent = True
    blocks_console = True

    def __init__(self, app, on_pick, foe_text=""):
        super().__init__(app)
        self.on_pick, self.foe_text = on_pick, foe_text
        party = app.state.party
        self.menu = Menu([""] * len(party))
        self.menu.i = next((i for i, c in enumerate(party) if c.hp > 0), 0)

    def _first_alive(self):
        return next(i for i, c in enumerate(self.app.state.party) if c.hp > 0)

    def _pick(self, i):
        self.app.pop()
        self.on_pick(i)

    def handle(self, a):
        r = self.menu.handle(a)
        if r == "back":
            self._pick(self._first_alive())
        elif r == "ok":
            c = self.app.state.party[self.menu.i]
            if c.hp <= 0:
                self.app.push(MessageScene(self.app, [f"{c.name} вырублен и в бой не годится."]))
            else:
                self._pick(self.menu.i)

    def draw(self, surf):
        d, party = self.app.data, self.app.state.party
        panel(surf, (50, 14, 380, 292))
        text(surf, "Кого выпустить первым?", 66, 22, 18, INK, True)
        if self.foe_text:
            text(surf, "Против: " + self.foe_text, 66, 46, 13, (150, 60, 50))
        for k, c in enumerate(party):
            y = 70 + k * 36
            sel = k == self.menu.i
            panel(surf, (60, y, 360, 33), (232, 240, 220) if sel else (255, 255, 255))
            surf.blit(creature_sprite(d, c.species_id, 28), (64, y + 2))
            gray = (150, 150, 150)
            text(surf, f"{c.name}  Lv{c.level}", 98, y + 2, 14, gray if c.hp <= 0 else INK, True)
            types_row(surf, d, c, 98, y + 18)
            hp_bar(surf, 250, y + 8, 100, c.hp, c.max_hp, 6)
            text(surf, f"{c.hp}/{c.max_hp}", 356, y + 4, 12, gray if c.hp <= 0 else INK)
            if c.status:
                text(surf, STATUS_RU[c.status], 356, y + 18, 11, (160, 60, 60), True)
            if c.hp <= 0:
                text(surf, "вырублен", 250, y + 18, 11, gray)
        text(surf, "Вверх/вниз - выбрать   Z - в бой   X - первый в списке", 62, 290, 11)
