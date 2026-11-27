from uml_common import HEAD, dot_render

INIT = 'shape=circle, style=filled, fillcolor=black, width=0.22, fixedsize=true, label=""'
FINAL = 'shape=doublecircle, style=filled, fillcolor=black, width=0.2, fixedsize=true, label=""'
ST = 'shape=box, style="rounded,filled", fillcolor="#FFFBE6"'


def st(nid, label, fill="#FFFBE6"):
    return f'{nid} [shape=box, style="rounded,filled", fillcolor="{fill}", margin="0.18,0.1", label="{label}"];'


def tr(a, b, label="", extra=""):
    return f'{a} -> {b} [label="{label}"{", " + extra if extra else ""}];'


def app_states():
    s = ["digraph state_app {", "rankdir=TB; nodesep=0.5; ranksep=0.7; splines=true;", HEAD]
    s += [f"i [{INIT}];", f"f [{FINAL}];"]
    s += [st("Title", "<B>Главное меню</B>\\n(TitleScene)", "#E8F4FF"), st("Starter", "<B>Выбор стартового бойца</B>\\n(StarterScene)"),
          st("World", "<B>Прогулка по карте</B>\\n(WorldScene)", "#E9F7E9"), st("Pause", "<B>Меню паузы</B>\\n(PauseScene)"),
          st("Screens", "<B>Экраны меню</B>\\nКоманда, Сумка, Бомждекс,\\nКрафт, Сохранение, Настройки"),
          st("Battle", "<B>Бой</B>\\n(BattleScene)", "#FDE8E8"), st("Evo", "<B>Эволюция</B>\\n(EvolutionScene)"), st("Learn", "<B>Выбор приёма</B>\\n(LearnMoveScene)"),
          st("Trans", "<B>Переход между локациями</B>\\n(TransitionScene)"), st("Inter", "<B>Взаимодействие</B>\\nПК, Меняла, кормёжка, блюдца"),
          st("Hub", "<B>Отладочный хаб</B>\\n(HubScene)", "#EFEFEF"), st("Exit", "<B>Подтверждение выхода</B>\\n(ChoiceScene)")]
    s = [x.replace("<B>", "").replace("</B>", "") for x in s]
    t = []
    t += [tr("i", "Title", "запуск игры")]
    t += [tr("Title", "Starter", "«Новая игра»"), tr("Starter", "World", "выбран боец"), tr("Title", "World", "«Продолжить» / «Загрузить»\\n[сохранение прочитано]")]
    t += [tr("Title", "Hub", "«Отладочный хаб»"), tr("Hub", "Title", "«В главное меню»"), tr("Title", "f", "«Выход»")]
    t += [tr("World", "Pause", "X / Esc"), tr("Pause", "World", "«Закрыть» / X")]
    t += [tr("Pause", "Screens", "выбран пункт меню"), tr("Screens", "Pause", "назад / сохранено")]
    t += [tr("Pause", "Exit", "«В главное меню» /\\n«Выйти из игры»"), tr("World", "Exit", "закрытие окна"), tr("Exit", "Title", "[в меню] сохранить / не сохранять"), tr("Exit", "f", "[из игры] сохранить / не сохранять"), tr("Exit", "World", "«Отмена»")]
    t += [tr("World", "Battle", "шаг по тайлу встреч [шанс 12%]\\nили разговор с тренером,\\nлегендарным"), tr("Battle", "World", "победа, поимка, побег;\\nпоражение: возврат к бочке"), tr("Battle", "Evo", "победа [есть эволюция\\nпо уровню]"), tr("Evo", "Learn", "[есть приём в очереди]"), tr("Evo", "World", "завершена или отменена"), tr("Learn", "World", "приём выбран / отказ")]
    t += [tr("World", "Trans", "встал на выход\\n[значок есть]"), tr("Trans", "World", "карта загружена"), tr("World", "Inter", "Z у объекта"), tr("Inter", "World", "закрыто")]
    s += t
    s.append("}")
    dot_render("04a_state_app", "\n".join(s))


def battle_states():
    s = ["digraph state_battle {", "rankdir=TB; nodesep=0.55; ranksep=0.75; splines=true;", HEAD]
    s += [f"i [{INIT}];", f"f [{FINAL}];"]
    s += [st("Play", "Проигрывание событий\\n(сообщения, анимация HP,\\nвыход бойцов)", "#E8F4FF"), st("Lead", "Выбор первого бойца\\n(LeadSelectScene)"), st("Choose", "Главное меню боя\\nБой / Сумка / Команда / Бежать", "#E9F7E9"),
          st("Moves", "Выбор приёма"), st("Bag", "Выбор предмета"), st("Target", "Выбор цели предмета"), st("Party", "Выбор замены"),
          st("Forced", "Принудительная замена\\n(боец вырублен)", "#FDE8E8"), st("End", "Бой окончен\\n(win / lose / run / caught)")]
    t = [tr("i", "Play", "start_enemy()\\nпоказан враг"),
         tr("Play", "Lead", "события кончились\\n[живых бойцов > 1]"), tr("Lead", "Play", "бойца выбрали / X\\nstart_player(lead)"),
         tr("Play", "Choose", "события кончились\\n[бой идёт]"),
         tr("Choose", "Moves", "«Бой»"), tr("Moves", "Choose", "X"), tr("Moves", "Play", "приём выбран\\nsubmit(move)"),
         tr("Choose", "Bag", "«Сумка»"), tr("Bag", "Choose", "X"), tr("Bag", "Play", "коробка брошена\\nsubmit(item)"), tr("Bag", "Target", "лечилка"), tr("Target", "Play", "цель выбрана\\nsubmit(item, цель)"),
         tr("Choose", "Party", "«Команда»"), tr("Party", "Choose", "X"), tr("Party", "Play", "боец выбран\\nsubmit(switch)"),
         tr("Choose", "Play", "«Бежать»\\nsubmit(run)"),
         tr("Play", "Forced", "события кончились\\n[боец вырублен, есть живые]"), tr("Forced", "Play", "замена выбрана\\nsubmit(switch)"),
         tr("Play", "End", "события кончились\\n[over = True]"), tr("End", "f", "on_done(result)")]
    s += t
    s.append("}")
    dot_render("04b_state_battle", "\n".join(s))


def legendary_states():
    s = ["digraph state_legendary {", "rankdir=LR; nodesep=0.6; ranksep=1.3; splines=true;", HEAD]
    s += [f"i [{INIT}];", f"f [{FINAL}];"]
    s += [st("idle", "idle\\nритуал не завершён", "#E8F4FF"), st("summoned", "summoned\\nпоявилось, ждёт боя", "#FFF3D6"), st("caught", "caught\\nпоймано навсегда", "#E9F7E9"), st("gone", "gone\\nушло до следующего значка", "#FDE8E8")]
    t = [tr("i", "idle", "новая игра"),
         tr("idle", "idle", "скормили корку / налили молоко\\n/ сделали шаг без отдыха"),
         tr("idle", "summoned", "ритуал выполнен\\n[10 корок / 3 блюдца / 500 шагов]"),
         tr("summoned", "caught", "бой: «поймано»"),
         tr("summoned", "gone", "бой: победа без поимки или побег\\n/ retry_badges = значков + 1"),
         tr("summoned", "summoned", "поражение [кормёжка, блюдца]"),
         tr("summoned", "idle", "поражение [бессонница]\\n/ счётчик шагов сброшен"),
         tr("gone", "idle", "получен следующий значок\\n/ прогресс сброшен"),
         tr("caught", "f", "")]
    s += t
    s.append("}")
    dot_render("04c_state_legendary", "\n".join(s))


def build():
    app_states()
    battle_states()
    legendary_states()
