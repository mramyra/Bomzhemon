from uml_common import HEAD, HERE, dot_render, FONT

ACTOR = f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0"><TR><TD><IMG SRC="{HERE / "actor.png"}"/></TD></TR><TR><TD><B>%s</B></TD></TR></TABLE>>'

UC = {
    "new": "Начать новую игру\\n(выбрать стартового бойца)", "load": "Продолжить / загрузить игру", "save": "Сохранить игру\\n(3 слота + автосохранение)",
    "exit": "Выйти в главное меню\\nили из игры", "move": "Ходить по карте", "travel": "Перейти в другую локацию",
    "battle": "Сражаться\\n(дикие, тренеры, бомжлидеры)", "lead": "Выбрать первого бойца", "action": "Выбрать действие в бою\\n(приём, сумка, смена, побег)",
    "catch": "Поймать существо коробкой", "team": "Управлять командой и ПК", "moves": "Менять приёмы", "items": "Использовать предметы",
    "evo": "Эволюционировать существо", "trade": "Обменяться у Менялы", "craft": "Скрафтить существо", "legend": "Призвать легендарное существо",
    "dex": "Смотреть Бомждекс", "settings": "Менять настройки", "console": "Пользоваться консолью отладки\\n(выдать существ, предметы, телепорт)",
    "hub": "Запустить тестовый бой\\n(отладочный хаб)",
}


GROUPS = [
    ("Сессия игры", ["new", "load", "save", "exit", "settings"]),
    ("Мир", ["move", "travel", "legend"]),
    ("Бой", ["battle", "lead", "action", "catch"]),
    ("Команда и развитие", ["team", "moves", "items", "evo", "trade", "craft", "dex"]),
    ("Отладка", ["console", "hub"]),
]


def build():
    s = ["digraph usecase {", "rankdir=LR; splines=line; nodesep=0.28; ranksep=1.7; newrank=true; compound=true;", HEAD]
    s.append(f'player [shape=plain, label={ACTOR % "Игрок"}];')
    s.append(f'dev [shape=plain, label={ACTOR % "Разработчик /<BR/>тестировщик"}];')
    s.append('subgraph cluster_sys { label="Система «Бомжемон»"; labeljust=l; fontsize=16; style="rounded"; color="#555555"; margin=16;')
    for gi, (title, keys) in enumerate(GROUPS):
        s.append(f'subgraph cluster_g{gi} {{ label="{title}"; fontsize=12; style="rounded,dashed"; color="#999999"; margin=10;')
        for k in keys:
            s.append(f'uc_{k} [shape=ellipse, style=filled, fillcolor="#FFFBE6", label="{UC[k]}", fontsize=11];')
        s.append("}")
    s.append("}")
    for k in ("new", "load", "save", "exit", "settings", "move", "battle", "team", "items", "trade", "craft", "dex"):
        s.append(f"player -> uc_{k} [arrowhead=none];")
    for k in ("console", "hub"):
        s.append(f"dev -> uc_{k} [arrowhead=none];")
    ext = lambda a, b: s.append(f'uc_{a} -> uc_{b} [style=dashed, label="«extend»", fontcolor="#1a5fb4", color="#1a5fb4", constraint=false];')
    inc = lambda a, b: s.append(f'uc_{a} -> uc_{b} [style=dashed, label="«include»", fontcolor="#a51d2d", color="#a51d2d"];')
    ext("travel", "move")
    ext("legend", "move")
    inc("battle", "lead")
    inc("battle", "action")
    ext("catch", "battle")
    ext("evo", "battle")
    ext("evo", "items")
    ext("evo", "trade")
    ext("moves", "team")
    ext("save", "exit")
    ext("console", "hub")
    s.append("}")
    dot_render("01_use_case", "\n".join(s))
