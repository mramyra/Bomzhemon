"""Экран боя: проигрывает события движка (game.battle.engine.Battle)."""
import math
import pygame

from game.battle.engine import Battle
from game.scenes.base import Scene
from game.scenes.lead_select import LeadSelectScene
from game.ui.sprites import creature_sprite
from game.ui.widgets import INK, PAPER, SHADE, Menu, font, hp_bar, panel, text, wrap, arrow

STATUS_TAG = {"psn": "ЯД", "brn": "ОЖ", "par": "ТРМ", "slp": "СОН"}

_box_cache = {}


def get_box_surface(size=72):
    if size not in _box_cache:
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        w, h = int(size * 0.8), int(size * 0.65)
        x0, y0 = (size - w) // 2, (size - h) // 2 + int(size * 0.1)

        # Тело коробки (песочный картон)
        pygame.draw.rect(s, (202, 154, 98), (x0, y0, w, h), border_radius=4)

        # Тень справа для объема
        shadow_w = max(4, int(w * 0.18))
        pygame.draw.rect(s, (170, 122, 72), (x0 + w - shadow_w, y0, shadow_w, h), border_top_right_radius=4, border_bottom_right_radius=4)

        # Скотч по центру вертикально
        tape_w = max(6, int(w * 0.22))
        tape_x = x0 + (w - tape_w) // 2
        pygame.draw.rect(s, (155, 108, 58), (tape_x, y0, tape_w, h))

        # Линия стыка клапанов сверху
        flap_y = y0 + int(h * 0.22)
        pygame.draw.line(s, (140, 95, 50), (x0, flap_y), (x0 + w, flap_y), 2)

        # Маркировка "стрелочки вверх" ↑↑
        arr_x = x0 + int(w * 0.12)
        arr_y = y0 + int(h * 0.45)
        arr_col = (75, 50, 30)
        for offset in (0, 8):
            ax = arr_x + offset
            pygame.draw.line(s, arr_col, (ax, arr_y + 8), (ax, arr_y), 2)
            pygame.draw.line(s, arr_col, (ax - 3, arr_y + 3), (ax, arr_y), 2)
            pygame.draw.line(s, arr_col, (ax + 3, arr_y + 3), (ax, arr_y), 2)

        # Контур
        pygame.draw.rect(s, (34, 34, 48), (x0, y0, w, h), 2, border_radius=4)
        _box_cache[size] = s
    return _box_cache[size]


class CatchAnim:
    """Анимация броска коробки, покачивания и исхода поимки с синхронизацией аудио."""

    def __init__(self, shakes, ok, bus=None, on_success=None):
        self.shakes = shakes
        self.ok = ok
        self.bus = bus
        self.on_success = on_success
        self.t = 0.0
        self.stage = "throw"  # throw -> shake -> finish
        self.done = False
        self.box_angle = 0.0
        self.box_pos = [110.0, 150.0]
        self.target_pos = (353.0, 86.0)
        self.enemy_visible = True
        self.particles = []

        if self.ok:
            self.max_shake_time = 2.17
        else:
            shake_limits = [0.30, 0.75, 1.45, 2.05]
            self.max_shake_time = shake_limits[min(shakes, 3)]

    def update(self, dt):
        self.t += dt

        # Обновление частиц (звёздочки / обрывки)
        for p in self.particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["life"] = max(0.0, p["life"] - dt)
        self.particles = [p for p in self.particles if p["life"] > 0]

        if self.stage == "throw":
            throw_duration = 0.35
            prog = min(1.0, self.t / throw_duration)
            start_x, start_y = 110.0, 150.0
            end_x, end_y = self.target_pos
            arc = math.sin(prog * math.pi) * 55.0
            self.box_pos[0] = start_x + (end_x - start_x) * prog
            self.box_pos[1] = start_y + (end_y - start_y) * prog - arc
            self.box_angle = prog * 360.0

            if prog >= 1.0:
                self.stage = "shake"
                self.t = 0.0
                self.box_pos = list(self.target_pos)
                self.box_angle = 0.0
                self.enemy_visible = False
                if self.bus:
                    self.bus.emit("box_shake")

        elif self.stage == "shake":
            st = self.t
            angle = 0.0
            # Три волны покачивания коробки, синхронизированные с пиками в box_shake.ogg
            for center in (0.22, 0.98, 1.72):
                dt_c = st - center
                if -0.12 <= dt_c <= 0.12:
                    angle = 15.0 * math.sin(dt_c / 0.12 * math.pi)
                    break
            self.box_angle = angle

            if st >= self.max_shake_time:
                self.stage = "finish"
                self.t = 0.0
                self.box_angle = 0.0
                if self.ok:
                    if self.bus:
                        self.bus.emit("catch_success")
                    if self.on_success:
                        self.on_success()
                    # 8 золотистых звездочек успеха
                    for i in range(8):
                        ang = i * (math.pi * 2 / 8)
                        spd = 50.0
                        self.particles.append({
                            "x": self.target_pos[0],
                            "y": self.target_pos[1] - 10,
                            "vx": math.cos(ang) * spd,
                            "vy": math.sin(ang) * spd - 10,
                            "life": 0.8,
                            "max_life": 0.8,
                            "color": (245, 205, 55),
                            "kind": "star"
                        })
                else:
                    if self.bus:
                        self.bus.emit("catch_fail")
                    self.enemy_visible = True
                    # Разлетающиеся кусочки картона
                    for i in range(7):
                        ang = -math.pi / 2 + (i - 3) * 0.35
                        spd = 75.0
                        self.particles.append({
                            "x": self.target_pos[0],
                            "y": self.target_pos[1],
                            "vx": math.cos(ang) * spd,
                            "vy": math.sin(ang) * spd,
                            "life": 0.5,
                            "max_life": 0.5,
                            "color": (195, 145, 90),
                            "kind": "chunk"
                        })

        elif self.stage == "finish":
            finish_duration = 0.9 if self.ok else 0.5
            if self.t >= finish_duration:
                self.done = True

    def draw(self, surf):
        # Частицы
        for p in self.particles:
            ratio = p["life"] / p["max_life"]
            sz = max(2, int(6 * ratio))
            if p["kind"] == "star":
                pts = [
                    (int(p["x"]), int(p["y"] - sz)),
                    (int(p["x"] + sz), int(p["y"])),
                    (int(p["x"]), int(p["y"] + sz)),
                    (int(p["x"] - sz), int(p["y"])),
                ]
                pygame.draw.polygon(surf, p["color"], pts)
                pygame.draw.polygon(surf, (34, 34, 48), pts, 1)
            else:
                rect = (int(p["x"] - sz), int(p["y"] - sz), sz * 2, sz * 2)
                pygame.draw.rect(surf, p["color"], rect)
                pygame.draw.rect(surf, (34, 34, 48), rect, 1)

        # Коробка (при неудаче на стадии finish она уже разорвана)
        if self.stage == "finish" and not self.ok:
            return

        box_surf = get_box_surface()
        if abs(self.box_angle) > 0.1:
            rotated = pygame.transform.rotate(box_surf, self.box_angle)
            rect = rotated.get_rect(center=(int(self.box_pos[0]), int(self.box_pos[1])))
            surf.blit(rotated, rect)
        else:
            rect = box_surf.get_rect(center=(int(self.box_pos[0]), int(self.box_pos[1])))
            surf.blit(box_surf, rect)


class BattleScene(Scene):
    blocks_console = True   # во время боя консоль не открывается
    is_battle = True

    def __init__(self, app, battle: Battle, on_done, ask_lead=True):
        """ask_lead: спрашивать, кем начать бой (если живых больше одного и не выключено в настройках)."""
        super().__init__(app)
        self.b, self.on_done = battle, on_done
        alive = [c for c in battle.player.party if c.hp > 0]
        self.lead_pending = bool(ask_lead and len(alive) > 1 and app.state.flags.get("ask_lead", True))
        self.disp = {"player": None, "enemy": None}
        self.queue = battle.start_enemy() if self.lead_pending else battle.start()
        self.phase, self.msg, self.wait_key, self.anim = "play", "", False, None
        self.catch_anim = None
        self._fled_sound_played = False
        self.main = Menu(["БОЙ", "СУМКА", "КОМАНДА", "БЕЖАТЬ"], cols=2)
        self.moves = self.party = self.bag = None
        self.bag_item = None
        bus = getattr(app, "events", None)
        if bus:
            bus.emit("battle_start", wild=battle.wild, enemy_name=battle.enemy_name)
        self._next()

    # ------------------------------------------------ воспроизведение событий
    def _next(self):
        bus = getattr(self.app, "events", None)
        while self.queue:
            e = self.queue.pop(0)
            t = e["t"]
            if t == "msg":
                self.msg, self.wait_key = e["text"], True
                if bus:
                    txt = e["text"]
                    if "Критический удар" in txt:
                        bus.emit("battle_crit")
                    elif "Очень эффективно" in txt:
                        bus.emit("battle_super_effective")
                    elif "Малоэффективно" in txt:
                        bus.emit("battle_not_effective")
                    elif "Промах" in txt:
                        bus.emit("battle_miss")
                    elif "свалил по-тихому" in txt:
                        if not self._fled_sound_played:
                            bus.emit("battle_flee")
                            self._fled_sound_played = True
                return
            if t == "hp":
                d = self.disp[e["side"]]
                d["hp_shown"] = float(e["from"])
                self.anim = e
                if bus:
                    if e["to"] < e["from"]:
                        bus.emit("battle_hit", side=e["side"], damage=e["from"] - e["to"])
                    elif e["to"] > e["from"]:
                        bus.emit("battle_heal", side=e["side"])
                return
            if t == "switch_in":
                self.disp[e["side"]] = dict(e, hp_shown=float(e["hp"]))
                if bus:
                    bus.emit("battle_switch", side=e["side"])
            elif t == "level":
                self.disp[e["side"]] = dict(e, hp_shown=float(e["hp"]))
                if bus:
                    bus.emit("level_up", side=e["side"])
            elif t == "status":
                self.disp[e["side"]]["status"] = e["status"]
            elif t == "faint":
                self.disp[e["side"]]["gone"] = True
                if bus:
                    bus.emit("battle_faint", side=e["side"])
            elif t == "catch":
                self.catch_anim = CatchAnim(
                    shakes=e.get("shakes", 0),
                    ok=bool(e.get("ok")),
                    bus=bus,
                    on_success=self._on_catch_success
                )
                return
            elif t == "end":
                if bus:
                    res = e.get("result")
                    if res in ("win", "caught"):
                        bus.emit("battle_victory")
                    elif res == "lose":
                        bus.emit("battle_defeat")
                    elif res in ("run", "fled"):
                        if not self._fled_sound_played:
                            bus.emit("battle_flee")
                            self._fled_sound_played = True
        # события кончились
        if self.lead_pending:                    # враг показался - теперь выбираем, кто выйдет первым
            self.lead_pending, self.phase, self.msg = False, "lead", ""
            foe = self.b.enemy.mon
            foe_text = f"Дикий {foe.name} Lv{foe.level}" if self.b.wild else f"{self.b.enemy_name} ({len(self.b.enemy.party)} бойц.)"
            self.app.push(LeadSelectScene(self.app, self._lead_chosen, foe_text))
            return
        if self.b.over:
            self.app.pop()
            self.on_done(self.b.result)
        elif self.b.awaiting_switch:
            self._open_party(forced=True)
        else:
            self.phase, self.msg = "choose", f"Что делать, {self.b.player.mon.name}?"
            self.main.i = 0

<<<<<<< HEAD
    def _on_catch_success(self):
        if self.disp.get("enemy"):
            self.disp["enemy"]["gone"] = True
=======
    def _lead_chosen(self, index):
        self.queue = self.b.start_player(index)
        self.phase = "play"
        self._next()
>>>>>>> 775e95b (intro credits legendary and one more maybe)

    def _submit(self, action):
        self.queue = self.b.submit(action)
        self.phase = "play"
        self._next()

    def update(self, dt):
        if self.catch_anim:
            self.catch_anim.update(dt)
            if self.catch_anim.done:
                self.catch_anim = None
                self._next()
            return
        if self.anim:
            e = self.anim
            d = self.disp[e["side"]]
            step = max(1.0, e["max"] * 0.9) * dt * 1.4 + 0.05
            if d["hp_shown"] > e["to"]:
                d["hp_shown"] = max(e["to"], d["hp_shown"] - step)
            else:
                d["hp_shown"] = min(e["to"], d["hp_shown"] + step)
            if d["hp_shown"] == e["to"]:
                d["hp"] = e["to"]
                self.anim = None
                self._next()

    # ------------------------------------------------ ввод
    def _open_party(self, forced=False):
        self.phase = "forced" if forced else "party"
        self.party = Menu([f"{c.name}  Lv{c.level}  {c.hp}/{c.max_hp}" for c in self.b.player.party])
        self.party.i = self.b.player.active
        self.msg = "Кого выпустить?"

    def handle(self, a):
        ph = self.phase
        if ph == "play":
            if self.wait_key and a == "ok" and not self.anim and not self.catch_anim:
                self.wait_key = False
                self._next()
        elif ph == "choose":
            r = self.main.handle(a)
            if r == "ok":
                i = self.main.i
                if i == 0:
                    ms = self.b.player.mon.moves
                    if not self.b.usable_slots(self.b.player):
                        self._submit(("move", -1))
                        return
                    self.moves = Menu([m["id"] for m in ms])
                    self.phase = "moves"
                elif i == 1:
                    inv = [(k, n) for k, n in self.b.bag.items() if n > 0 and self.app.data.items[k]["kind"] in ("catch", "heal", "cure") and (self.b.wild or self.app.data.items[k]["kind"] != "catch")]
                    self.bag = (inv, Menu([f"{self.app.data.items[k]['name']} x{n}" for k, n in inv] or ["(пусто)"]))
                    self.phase = "bag"
                elif i == 2:
                    self._open_party()
                else:
                    self._submit(("run",))
        elif ph == "moves":
            r = self.moves.handle(a)
            if r == "back":
                self.phase = "choose"
            elif r == "ok":
                self._submit(("move", self.moves.i))
        elif ph == "bag":
            inv, menu = self.bag
            r = menu.handle(a)
            if r == "back":
                self.phase = "choose"
            elif r == "ok" and inv:
                item = inv[menu.i][0]
                if self.app.data.items[item]["kind"] == "catch":
                    bus = getattr(self.app, "events", None)
                    if bus:
                        bus.emit("box_throw")
                    self._submit(("item", item))
                else:
                    self.bag_item = item
                    self._open_party()
                    self.phase = "item_target"
        elif ph in ("party", "forced", "item_target"):
            r = self.party.handle(a)
            if r == "back" and ph != "forced":
                self.phase = "choose"
            elif r == "ok":
                if ph == "item_target":
                    self._submit(("item", self.bag_item, self.party.i))
                else:
                    self._submit(("switch", self.party.i))

    # ------------------------------------------------ рисование
    def _info(self, surf, rect, d, show_num):
        panel(surf, rect)
        x, y, w, _ = rect
        text(surf, d["name"], x + 10, y + 6, 16, bold=True)
        text(surf, f"Lv{d['level']}", x + w - 52, y + 6, 14)
        if d.get("status"):
            text(surf, STATUS_TAG[d["status"]], x + 10, y + 27, 12, (160, 60, 60), True)
        text(surf, "HP", x + 40, y + 28, 11)
        hp_bar(surf, x + 60, y + 31, w - 76, d["hp_shown"], d["max"])
        if show_num:
            text(surf, f"{int(round(d['hp_shown']))}/{d['max']}", x + w - 82, y + 42, 12)

    def draw(self, surf):
        surf.fill(PAPER)
        pygame.draw.rect(surf, (200, 220, 190), (0, 0, 480, 150))
        pygame.draw.rect(surf, (172, 190, 160), (0, 150, 480, 82))
        pygame.draw.ellipse(surf, SHADE, (270, 100, 170, 30))
        pygame.draw.ellipse(surf, SHADE, (30, 180, 190, 36))
        data = self.app.data
        e, p = self.disp["enemy"], self.disp["player"]
        enemy_hidden = bool(self.catch_anim and not self.catch_anim.enemy_visible)
        if e and not e.get("gone") and not enemy_hidden:
            enemy_sprite = creature_sprite(data, e["species"], 96)
            enemy_sprite = pygame.transform.flip(enemy_sprite, True, False)
            surf.blit(enemy_sprite, (305, 28))
        if p and not p.get("gone"):
            player_sprite = creature_sprite(data, p["species"], 120, back=True)
            player_sprite = pygame.transform.flip(player_sprite, True, False)
            surf.blit(player_sprite, (50, 98))
        if self.catch_anim:
            self.catch_anim.draw(surf)
        if e:
            self._info(surf, (14, 14, 210, 56), e, False)
        if p:
            self._info(surf, (250, 150, 216, 66), p, True)
        # нижняя панель
        panel(surf, (8, 232, 464, 80))
        ph = self.phase
        if ph in ("play", "choose", "forced", "party", "item_target"):
            for k, ln in enumerate(wrap(self.msg, 250 if ph == "choose" else 440)[:3]):
                text(surf, ln, 20, 242 + k * 22)
        if ph == "play" and self.wait_key and not self.anim and not self.catch_anim:
            arrow(surf, 452, 292, 6)
        if ph == "choose":
            self.main.draw(surf, 290, 246, 90, 26, 16)
        elif ph == "moves":
            mv = self.app.data.moves
            slots = self.b.player.mon.moves
            for k, m in enumerate(slots):
                x, y = 28 + (k % 2) * 200, 244 + (k // 2) * 28
                if k == self.moves.i:
                    arrow(surf, x - 14, y + 3, 7)
                text(surf, mv[m["id"]]["name"], x, y, 15)
                text(surf, f"{m['pp']}/{m['max_pp']}", x + 130, y + 2, 12)
            cur = mv[slots[self.moves.i]["id"]]
            text(surf, f"{data.types[cur['type']]['name']}  сила {cur['power'] or '-'}", 28, 296, 12)
        elif ph == "bag":
            self.bag[1].draw(surf, 28, 244, size=15)
        elif ph in ("party", "forced", "item_target"):
            # список команды поверх сцены
            panel(surf, (110, 20, 260, 200))
            self.party.draw(surf, 124, 32, 240, 30, 15)
