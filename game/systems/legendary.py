"""Легендарные существа: призыв и получение. Чистая логика без pygame (экраны - game/scenes/legendary_scene.py).
Состояние: state.flags["legendary"][id] = {"status", "progress", "retry_badges"}, плюс счётчики шагов в state.flags.
Статусы: idle (ритуал не завершён) -> summoned (появилось, ждёт боя) -> caught | gone (ушло, вернётся после следующего значка).
Виды ритуалов (kind в data/legendaries.json):
  feeder   - кормёжка стаи: нужны корки хлеба и птица в команде, N скармливаний у кормушки на карте
  insomnia - бессонница: N шагов без отдыха у бочки (+ ускоритель-предмет), по пути - бред и миражи
  saucers  - молочный след: налить молоко во все блюдца (по нескольку на карте, в разных районах), потом легендарное приходит к первому
  planned  - заготовка: способ призыва ещё не придуман"""
ACTIVE_KINDS = ("feeder", "insomnia", "saucers")
POISON_TICK_STEPS = 4


def entry(state, lid):
    return state.flags.setdefault("legendary", {}).setdefault(lid, {"status": "idle", "progress": 0, "retry_badges": 0})


def refresh(state, lid):
    """Ушедшее легендарное возвращается, когда значков стало больше, чем в момент ухода."""
    e = entry(state, lid)
    if e["status"] == "gone" and len(state.badges) >= e["retry_badges"]:
        e.update(status="idle", progress=0, filled=[])
    return e


def defs(data, kind=None):
    return {k: v for k, v in data.legendaries.items() if v.get("kind") in ((kind,) if kind else ACTIVE_KINDS)}


def for_species(data, species_id):
    return next((k for k, v in data.legendaries.items() if v["species"] == species_id), None)


# ---------------------------------------------------------------- кормёжка (Голубиный король)
def can_feed(data, state, lid):
    """-> (можно ли, строки-причина)."""
    L, e = data.legendaries[lid], refresh(state, lid)
    if L["kind"] != "feeder":
        return False, ["Тут нечего кормить."]
    if e["status"] == "caught":
        return False, L["done_lines"]
    if e["status"] == "gone":
        return False, L["away_lines"]
    if e["status"] == "summoned":
        return False, L["waiting_lines"]
    if not any(L["party_type"] in c.types for c in state.party):
        return False, L["need_party_lines"]
    if state.bag.get(L["item"], 0) <= 0:
        return False, L["no_item_lines"]
    return True, []


def feed(data, state, lid):
    """Скормить одну единицу. -> {"ok", "lines", "summoned"}."""
    ok, why = can_feed(data, state, lid)
    if not ok:
        return {"ok": False, "lines": why, "summoned": False}
    L, e = data.legendaries[lid], entry(state, lid)
    state.bag[L["item"]] -= 1
    e["progress"] += 1
    lines = list(L["feed_lines"].get(str(e["progress"]), L["feed_lines"]["default"]))
    summoned = e["progress"] >= L["need"]
    if summoned:
        e["status"] = "summoned"
        lines += L["appear_lines"]
    return {"ok": True, "lines": lines, "summoned": summoned}


# ---------------------------------------------------------------- молочный след (Бингус)
def can_fill(data, state, lid, index):
    """Можно ли налить молоко в блюдце №index. -> (можно ли, строки-причина)."""
    L, e = data.legendaries[lid], refresh(state, lid)
    if L["kind"] != "saucers":
        return False, ["Тут нечего наливать."]
    if e["status"] == "caught":
        return False, L["done_lines"]
    if e["status"] == "gone":
        return False, L["away_lines"]
    if e["status"] == "summoned":
        return False, L["waiting_lines"]
    if index in e.get("filled", []):
        return False, L["already_lines"]
    if state.bag.get(L["item"], 0) <= 0:
        return False, L["no_item_lines"]
    return True, []


def fill(data, state, lid, index):
    """Налить одну порцию. Когда налиты все блюдца - легендарное появляется. -> {"ok", "lines", "summoned"}."""
    ok, why = can_fill(data, state, lid, index)
    if not ok:
        return {"ok": False, "lines": why, "summoned": False}
    L, e = data.legendaries[lid], entry(state, lid)
    state.bag[L["item"]] -= 1
    e.setdefault("filled", []).append(index)
    e["progress"] = len(e["filled"])
    lines = list(L["fill_lines"].get(str(e["progress"]), L["fill_lines"]["default"]))
    summoned = e["progress"] >= L["need"]
    if summoned:
        e["status"] = "summoned"
        lines = list(L["appear_lines"])
    return {"ok": True, "lines": lines, "summoned": summoned}


def is_filled(state, lid, index):
    return index in entry(state, lid).get("filled", [])


# ---------------------------------------------------------------- бессонница (Белочка)
def steps_awake(state):
    return state.flags.get("steps_awake", 0)


def hallucinating(data, state):
    """Идёт ли бред: есть ли ожидающее «бессонное» легендарное и пройдено ли достаточно шагов."""
    n = steps_awake(state)
    return any(refresh(state, lid)["status"] == "idle" and n >= L["hallucination_from"] for lid, L in defs(data, "insomnia").items())


def step_awake(data, state):
    """Один шаг по миру: счётчики, отравление в пути, подсказка и призыв. -> [("hint", строки) | ("summon", id)]."""
    f = state.flags
    f["steps_awake"] = steps_awake(state) + 1
    f["steps_total"] = f.get("steps_total", 0) + 1
    if f["steps_total"] % POISON_TICK_STEPS == 0:           # отравленные теряют по 1 HP на ходу (но не падают в обморок)
        for c in state.party:
            if c.status == "psn" and c.hp > 1:
                c.hp -= 1
    events = []
    for lid, L in defs(data, "insomnia").items():
        e = refresh(state, lid)
        if e["status"] != "idle":
            continue
        if f["steps_awake"] == L["hallucination_from"]:
            events.append(("hint", L["hint_lines"]))
        if f["steps_awake"] >= L["steps"]:
            e["status"] = "summoned"
            events.append(("summon", lid))
    return events


def rest(data, state):
    """Отдых у бочки (или откачали после поражения): бессонница сбрасывается. True - если бред был."""
    had = hallucinating(data, state)
    state.flags["steps_awake"] = 0
    return had


def use_ritual_item(data, state, item_id):
    """Предмет-ускоритель из сумки. -> (потрачен ли, строки)."""
    for lid, L in defs(data, "insomnia").items():
        if L["accelerator"] != item_id:
            continue
        e = refresh(state, lid)
        if e["status"] == "caught":
            return False, L["done_lines"]
        if e["status"] == "gone":
            return False, L["away_lines"]
        if e["status"] != "idle":
            return False, L["no_effect_lines"]
        for c in state.party:                              # плата: вся команда отравлена (кроме ядовитых и уже больных)
            if c.hp > 0 and not c.status and "poison" not in c.types:
                c.status = "psn"
        state.flags["steps_awake"] = max(steps_awake(state), L["accelerate_to"])
        return True, L["accelerate_lines"]
    return False, ["Тут это не поможет."]


# ---------------------------------------------------------------- итог встречи
def finish_encounter(data, state, lid, result):
    """Применяет итог боя с легендарным. -> строки для показа."""
    L, e = data.legendaries[lid], entry(state, lid)
    if result == "caught":
        e["status"] = "caught"
        return L["caught_lines"]
    if result in ("win", "run"):                           # победил, не поймав, или сбежал - ушло до следующего значка
        e.update(status="gone", retry_badges=len(state.badges) + 1, progress=0, filled=[])
        state.flags["steps_awake"] = 0
        return L["gone_lines"]
    # поражение: кормёжка - король остаётся у кормушки, бессонница - сбрасывается
    if L["kind"] == "insomnia":
        e["status"] = "idle"
        state.flags["steps_awake"] = 0
    return []
