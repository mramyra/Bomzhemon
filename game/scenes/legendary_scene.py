"""Сцены призыва легендарных: кормёжка у кормушки и сама встреча (сценка -> бой без побега)."""
from game.scenes import flow
from game.scenes.base import ChoiceScene, MessageScene
from game.systems import legendary


def feed_flow(app, lid):
    """Подошёл к кормушке: проверить условия, спросить, сколько скормить, показать результат."""
    d, st = app.data, app.state
    L = d.legendaries[lid]
    ok, why = legendary.can_feed(d, st, lid)
    if not ok:
        app.push(MessageScene(app, why))
        return
    e = legendary.entry(st, lid)
    q = f"Скормить корку хлеба? (в сумке: {st.bag.get(L['item'], 0)}, скормлено: {e['progress']}/{L['need']})"

    def choose(i):
        if i != 0:
            return
        res = legendary.feed(d, st, lid)
        app.push(MessageScene(app, res["lines"]))
        bus = getattr(app, "events", None)
        if bus:
            bus.emit("legendary_fed", legendary=lid, progress=legendary.entry(st, lid)["progress"], summoned=res["summoned"])
    app.push(ChoiceScene(app, q, ["Скормить", "Уйти"], choose))


def fill_flow(app, lid, index):
    """Подошёл к блюдцу: проверить условия, спросить, налить молоко, показать результат."""
    d, st = app.data, app.state
    L = d.legendaries[lid]
    ok, why = legendary.can_fill(d, st, lid, index)
    if not ok:
        app.push(MessageScene(app, why))
        return
    e = legendary.entry(st, lid)
    q = f"Налить молока в блюдце? (в сумке: {st.bag.get(L['item'], 0)}, налито блюдец: {e['progress']}/{L['need']})"

    def choose(i):
        if i != 0:
            return
        res = legendary.fill(d, st, lid, index)
        app.push(MessageScene(app, res["lines"]))
        bus = getattr(app, "events", None)
        if bus:
            bus.emit("legendary_fed", legendary=lid, progress=legendary.entry(st, lid)["progress"], summoned=res["summoned"])
    app.push(ChoiceScene(app, q, ["Налить", "Уйти"], choose))


def start_encounter(app, lid, on_after=None):
    """Сценка с репликами и бой без возможности убежать. Итог применяется к состоянию ритуала, затем on_after(result)."""
    d, st = app.data, app.state
    L = d.legendaries[lid]
    foe = d.make_creature(L["species"], L["level"])
    district = st.pos.get("map") or "dump"

    def after(result):
        lines = legendary.finish_encounter(d, st, lid, result)
        if lines:
            app.push(MessageScene(app, lines, on_done=(lambda: on_after(result)) if on_after else None))
        elif on_after:
            on_after(result)

    def go():
        bus = getattr(app, "events", None)
        if bus:
            bus.emit("legendary_battle", legendary=lid)
        flow.start_wild(app, district, on_finish=after, foe=foe, can_run=False)

    app.push(MessageScene(app, L["intro"], on_done=go))
