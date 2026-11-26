"""Общий сценарий боёв: запуск и разбор итогов (используется картой мира и отладочным хабом)."""
from game.battle.engine import Battle
from game.scenes.base import MessageScene
from game.scenes.battle_scene import BattleScene
from game.scenes.evolution_scene import evolve_chain
from game.scenes.screens import learn_chain


def after_battle(app, b, result, tid=None):
    """Применяет итоги боя к состоянию игрока, возвращает список сообщений."""
    st, d, msgs = app.state, app.data, []
    if result == "caught":
        where = st.add_creature(b.caught)
        msgs.append(f"{b.caught.name} " + ("в команде." if where == "party" else "отправлен в ПК (команда полна)."))
    elif result == "win" and tid:
        tr = d.trainers[tid]
        st.defeated.add(tid)
        st.money += tr["reward"]
        msgs.append(f"{tr['name']} проиграл и отдаёт {tr['reward']} монет.")
        if tr.get("badge") and tr["badge"] not in st.badges:
            st.badges.append(tr["badge"])
            msgs.append("Получен значок бомжлидера!")
            bus = getattr(app, "events", None)
            if bus:
                bus.emit("badge_obtained", badge=tr["badge"])
    elif result == "lose":
        st.heal_party()
        msgs.append("Тебя откачали. Всё как будто ничего и не было.")
    return msgs


def _run(app, battle, tid, on_finish):
    def done(result):
        msgs = after_battle(app, battle, result, tid)

        def finish():   # после сообщений: эволюции (с анимацией) -> выучка ждущих приёмов -> вернуть управление
            def learn():
                learn_chain(app, [c for c in app.state.party if c.pending_moves], (lambda: on_finish(result)) if on_finish else None)
            evolve_chain(app, learn)
        if msgs:
            app.push(MessageScene(app, msgs, on_done=finish))
        else:
            finish()
    app.push(BattleScene(app, battle, done))


def start_wild(app, district, on_finish=None, foe=None, can_run=True):
    st, d = app.state, app.data
    foe = foe or d.roll_encounter(district)
    st.seen.add(foe.species_id)
    _run(app, Battle(d, st.party, [foe], wild=True, bag=st.bag, can_run=can_run), None, on_finish)


def start_trainer(app, tid, on_finish=None):
    st, d = app.state, app.data
    tr = d.trainers[tid]
    party = [d.make_creature(sp, lv, iv=tr.get("iv", 15)) for sp, lv in tr["party"]]
    st.seen.update(c.species_id for c in party)
    _run(app, Battle(d, st.party, party, wild=False, bag=st.bag, enemy_name=tr["name"]), tid, on_finish)


def start_custom(app, player_party, enemy_party, on_finish=None):
    """Запуск кастомного боя с указанными командами."""
    st, d = app.state, app.data
    st.seen.update(c.species_id for c in enemy_party)
    _run(app, Battle(d, player_party, enemy_party, wild=True, bag=st.bag, enemy_name="Кастомный враг"), None, on_finish)
