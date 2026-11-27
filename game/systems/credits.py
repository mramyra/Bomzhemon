"""Титры: данные, раскладка бегущей строки, таймлайн карточек. Чистая логика без pygame (рисует game/scenes/intro.py)."""
import math

ROW_H, HEAD_H, GAP = 80, 44, 6          # высота строки роли, заголовка раздела, отступ после заголовка
ROLL_SPEED = 50.0                         # пикселей в секунду
FAST_FACTOR = 4.0                         # во сколько раз быстрее, пока зажата стрелка вниз
VIEW_H = 320
KINDS = ("studio", "logo", "roll", "disclaimer")
FADE = 0.6


def validate(cfg):
    """Список ошибок структуры credits.json."""
    errs = []
    for key in ("order", "about_order"):
        v = cfg.get(key)
        if not isinstance(v, list) or not v or any(k not in KINDS for k in v):
            errs.append(f"credits.{key}: список из {KINDS}")
    if not isinstance(cfg.get("studio"), list) or not all(isinstance(x, str) for x in cfg.get("studio", [])):
        errs.append("credits.studio: список строк")
    lg = cfg.get("logo", {})
    if not lg.get("title"):
        errs.append("credits.logo.title обязателен")
    roll = cfg.get("roll")
    if not isinstance(roll, list) or not roll:
        errs.append("credits.roll: непустой список")
    else:
        for i, e in enumerate(roll):
            if "heading" in e:
                continue
            if not e.get("role") or not e.get("name"):
                errs.append(f"credits.roll[{i}]: нужны role и name (или heading)")
            if "photo" in e and not isinstance(e["photo"], str):
                errs.append(f"credits.roll[{i}].photo: имя файла")
    ds = cfg.get("disclaimer", {})
    if not ds.get("title") or not ds.get("lines"):
        errs.append("credits.disclaimer: нужны title и lines")
    return errs


def roll_layout(roll):
    """-> ([(y, запись)], общая высота). y считается от верха бегущей строки."""
    y, rows = 0, []
    for e in roll:
        rows.append((y, e))
        y += (HEAD_H + GAP) if "heading" in e else ROW_H
    return rows, y


def roll_duration(roll, speed=ROLL_SPEED, view_h=VIEW_H):
    """Сколько секунд бежит лента: от появления первой строки снизу до ухода последней вверх."""
    _, total = roll_layout(roll)
    return (view_h + total) / speed


def roll_offset(t, speed=ROLL_SPEED):
    return t * speed


def disclaimer_seconds(ds):
    chars = sum(len(x) for x in ds["lines"]) + len(ds["title"])
    return max(6.0, min(18.0, 3.0 + chars / 22.0))


def build_steps(cfg, mode="launch"):
    """Список шагов [{"kind", "dur"}]. mode: launch - порядок order, about - about_order."""
    order = cfg["order"] if mode == "launch" else cfg["about_order"]
    out = []
    for k in order:
        if k == "studio":
            dur = float(cfg.get("studio_seconds", 3.4))
        elif k == "logo":
            dur = float(cfg.get("logo_seconds", 3.6))
        elif k == "roll":
            dur = roll_duration(cfg["roll"])
        else:
            dur = disclaimer_seconds(cfg["disclaimer"])
        out.append({"kind": k, "dur": dur})
    return out


def fade_alpha(t, dur, fade=FADE):
    """Видимость карточки 0..1: плавно появляется и гаснет."""
    if dur <= 0:
        return 0.0
    if t < fade:
        return max(0.0, t / fade)
    if t > dur - fade:
        return max(0.0, (dur - t) / fade)
    return 1.0


def placeholder_color(name):
    """Стабильный цвет заглушки-фото по имени файла."""
    h = sum(ord(c) * (i + 1) for i, c in enumerate(str(name)))
    return (70 + h * 37 % 120, 70 + h * 17 % 120, 90 + h * 53 % 120)


def initials(name):
    parts = [p for p in str(name).replace("(", " ").split() if p[:1].isalnum()]
    return "".join(p[0].upper() for p in parts[:2]) or "?"
