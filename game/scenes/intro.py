"""Титры при запуске и экран «Об игре»: карточки (студия, логотип), бегущая строка ролей с фото, дисклеймер.
Esc/X - пропустить всё, Z/Enter - следующая карточка, зажатая стрелка вниз - ускорить ленту.
Данные - data/credits.json, фото - assets/credits/. События для звука: intro_start / intro_card / intro_skip / intro_end (app.events)."""
import pygame

from game.core import paths
from game.scenes.base import Scene
from game.systems import credits as C
from game.ui.widgets import font, text, wrap

W, H = 480, 320
BG = (10, 12, 22)
GOLD, SOFT, WHITE = (240, 200, 90), (170, 180, 205), (245, 245, 250)
PHOTO = 64


class IntroScene(Scene):
    blocks_console = True
    scene_music = "credits"          # нет credits.* - audio подставит title (музыка меню)

    def __init__(self, app, mode="launch"):
        """mode: launch - при запуске игры (потом открывается главное меню), about - из пункта «Об игре»."""
        super().__init__(app)
        self.cfg, self.mode = app.data.credits, mode
        self.steps = C.build_steps(self.cfg, mode)
        self.rows, self.roll_h = C.roll_layout(self.cfg["roll"])
        self.i, self.t, self.time = 0, 0.0, 0.0
        self._photos = {}
        self._emit("intro_start", mode=mode)
        self._emit("intro_card", kind=self.steps[0]["kind"])

    # ------------------------------------------------------------ события и управление
    def _emit(self, name, **kw):
        bus = getattr(self.app, "events", None)
        if bus:
            bus.emit(name, **kw)

    @property
    def step(self):
        return self.steps[self.i]

    def _finish(self):
        self._emit("intro_end", mode=self.mode)
        if self in self.app.stack:
            self.app.stack.remove(self)
        top = self.app.stack[-1] if self.app.stack else None
        audio = getattr(self.app, "audio", None)
        if top is not None and audio is not None:
            audio.update_scene_music(top)   # вернуть музыку сцены под титрами (title и т.п.)
        elif audio is not None:
            audio.stop_music()

    def _next(self):
        self.i, self.t = self.i + 1, 0.0
        if self.i >= len(self.steps):
            self._finish()
        else:
            self._emit("intro_card", kind=self.step["kind"])

    def handle(self, a):
        if a == "back":                       # пропустить всё
            self._emit("intro_skip", mode=self.mode)
            self._finish()
        elif a == "ok":                       # следующая карточка
            self._next()

    def update(self, dt):
        self.time += dt
        fast = self.step["kind"] == "roll" and "down" in getattr(self.app, "held", ())
        self.t += dt * (C.FAST_FACTOR if fast else 1.0)
        if self.t >= self.step["dur"]:
            self._next()

    # ------------------------------------------------------------ фото
    def _photo(self, name, label):
        """Квадратное фото 64x64 из assets/credits/<name> (обрезка по центру); нет файла - заглушка-силуэт."""
        if name in self._photos:
            return self._photos[name]
        img = None
        path = paths.asset(f"assets/credits/{name}") if name else None
        if path is not None and path.exists():
            try:
                src = pygame.image.load(str(path)).convert_alpha()
                w, h = src.get_size()
                s = min(w, h)
                img = pygame.transform.smoothscale(src.subsurface(((w - s) // 2, (h - s) // 2, s, s)), (PHOTO, PHOTO))
            except (pygame.error, ValueError):
                img = None
        if img is None:
            img = pygame.Surface((PHOTO, PHOTO))
            col = C.placeholder_color(name or label)
            img.fill(col)
            dark = tuple(max(0, c - 60) for c in col)
            pygame.draw.circle(img, dark, (PHOTO // 2, 24), 12)
            pygame.draw.ellipse(img, dark, (12, 38, PHOTO - 24, 40))
            t = font(14, True).render(C.initials(label), True, (255, 255, 255))
            img.blit(t, (PHOTO // 2 - t.get_width() // 2, PHOTO - 18))
        self._photos[name] = img
        return img

    # ------------------------------------------------------------ рисование
    def _centered(self, surf, s, y, size, color=WHITE, bold=False):
        r = font(size, bold).render(s, True, color)
        surf.blit(r, (W // 2 - r.get_width() // 2, y))

    def _card_studio(self, surf):
        lines = self.cfg["studio"]
        y = H // 2 - 14 * len(lines)
        for k, ln in enumerate(lines):
            self._centered(surf, ln, y + k * 30, 20 if k == 0 else 16, WHITE if k == 0 else SOFT, k == 0)

    def _card_logo(self, surf):
        lg = self.cfg["logo"]
        self._centered(surf, lg["title"], 100, 56, GOLD, True)
        if lg.get("tagline"):
            self._centered(surf, lg["tagline"], 176, 16, SOFT)
        if lg.get("version"):
            self._centered(surf, lg["version"], 290, 12, (110, 118, 140))

    def _card_roll(self, surf):
        off = C.roll_offset(self.t)
        for y, e in self.rows:
            sy = H - off + y
            if "heading" in e:
                if -C.HEAD_H < sy < H:
                    self._centered(surf, e["heading"], int(sy + 10), 19, GOLD, True)
                continue
            if sy < -C.ROW_H or sy > H:
                continue
            surf.blit(self._photo(e.get("photo"), e["name"]), (96, int(sy + 8)))
            pygame.draw.rect(surf, SOFT, (96, int(sy + 8), PHOTO, PHOTO), 2)
            text(surf, e["role"], 176, int(sy + 14), 13, SOFT)
            for k, ln in enumerate(wrap(e["name"], 280, 19)[:2]):
                text(surf, ln, 176, int(sy + 34 + k * 20), 19, WHITE, True)

    def _card_disclaimer(self, surf):
        ds = self.cfg["disclaimer"]
        self._centered(surf, ds["title"], 16, 17, GOLD, True)
        for size in (14, 13, 12, 11):          # подбираем размер, чтобы весь текст влез
            lines = []
            for ln in ds["lines"]:
                lines += wrap(ln, 430, size) + [""]
            lh = size + 4
            if len(lines) * lh <= H - 70:
                break
        for k, ln in enumerate(lines):
            text(surf, ln, 24, 48 + k * lh, size, WHITE)

    def draw(self, surf):
        surf.fill(BG)
        kind = self.step["kind"] if self.i < len(self.steps) else "studio"
        {"studio": self._card_studio, "logo": self._card_logo, "roll": self._card_roll, "disclaimer": self._card_disclaimer}[kind](surf)
        a = C.fade_alpha(self.t, self.step["dur"]) if self.i < len(self.steps) else 0.0
        if a < 1.0:                                              # плавное появление и затухание
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(255 * (1 - a))))
            surf.blit(ov, (0, 0))
        hint = "Esc - пропустить   Z - дальше" + ("   вниз - быстрее" if kind == "roll" else "")
        text(surf, hint, 10, H - 18, 11, (96, 104, 128))
