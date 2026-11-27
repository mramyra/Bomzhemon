from uml_common import HEAD, dot_render

INIT = 'shape=circle, style=filled, fillcolor=black, width=0.22, fixedsize=true, label=""'
FINAL = 'shape=doublecircle, style=filled, fillcolor=black, width=0.2, fixedsize=true, label=""'


class Act:
    def __init__(self, name, rankdir="TB"):
        self.name, self.lines = name, [f"digraph {name} {{", f"rankdir={rankdir}; nodesep=0.45; ranksep=0.5; splines=true;", HEAD]

    def start(self, nid="start"):
        self.lines.append(f"{nid} [{INIT}];")

    def end(self, nid="end"):
        self.lines.append(f"{nid} [{FINAL}];")

    def act(self, nid, label, fill="#FFFBE6"):
        self.lines.append(f'{nid} [shape=box, style="rounded,filled", fillcolor="{fill}", margin="0.16,0.09", label="{label}"];')

    def dec(self, nid, label):
        self.lines.append(f'{nid} [shape=diamond, style=filled, fillcolor="#E8F4FF", margin="0.02,0.02", label="{label}", fontsize=10];')

    def merge(self, nid):
        self.lines.append(f'{nid} [shape=diamond, style=filled, fillcolor="#E8F4FF", width=0.28, height=0.28, label="", fixedsize=true];')

    def e(self, a, b, label="", extra=""):
        self.lines.append(f'{a} -> {b} [label="{label}"{", " + extra if extra else ""}];')

    def raw(self, text):
        self.lines.append(text)

    def render(self, fname):
        self.lines.append("}")
        dot_render(fname, "\n".join(self.lines))


def wild_battle():
    a = Act("act_battle")
    a.start(); a.end("end")
    a.raw('subgraph cluster_world { label="Карта (WorldScene)"; style="rounded"; color="#4a8f4a"; fontsize=12; margin=12;')
    a.act("A1", "Игрок делает шаг по карте", "#E9F7E9")
    a.dec("D1", "Тайл встреч\\nи шанс 12%?")
    a.act("A0", "Продолжить прогулку", "#E9F7E9")
    a.act("A2", "Выбрать случайное существо района\\n(roll_encounter), создать Battle", "#E9F7E9")
    a.raw("}")
    a.raw('subgraph cluster_battle { label="Бой (BattleScene + Battle)"; style="rounded"; color="#b04a4a"; fontsize=12; margin=12;')
    a.act("B1", "Показать врага:\\n«Из кустов вылез дикий …»", "#FDE8E8")
    a.dec("D2", "Живых бойцов > 1\\nи выбор включён?")
    a.act("B2", "Игрок выбирает первого бойца\\n(вверх/вниз, Z)", "#FDE8E8")
    a.merge("M1")
    a.act("B3", "Выпустить бойца:\\n«Вперёд, …!»", "#FDE8E8")
    a.merge("M2")
    a.act("B4", "Игрок выбирает действие", "#FDE8E8")
    a.dec("D3", "Действие?")
    a.act("B5", "Выбрать приём", "#FDE8E8")
    a.act("B6", "Враг выбирает приём (ИИ)", "#FDE8E8")
    a.act("B7", "Упорядочить ход:\\nприоритет, скорость", "#FDE8E8")
    a.act("B8", "Применить приёмы по очереди:\\nточность, урон, эффекты", "#FDE8E8")
    a.act("B9", "Бросить коробку:\\nшанс по HP, статусу, виду", "#FDE8E8")
    a.dec("D4", "Поймано?")
    a.act("B11", "Сменить бойца", "#FDE8E8")
    a.act("B12", "Попытка побега", "#FDE8E8")
    a.dec("D5", "Удалось?")
    a.act("B10", "Враг атакует", "#FDE8E8")
    a.merge("M3")
    a.act("B13", "Конец хода:\\nяд, ожог", "#FDE8E8")
    a.dec("D6", "Бой окончен?")
    a.dec("D7", "Результат?")
    a.raw("}")
    a.raw('subgraph cluster_after { label="После боя (flow)"; style="rounded"; color="#6a4a9f"; fontsize=12; margin=12;')
    a.act("C6", "Добавить пойманного\\nв команду или ПК", "#F3EAFB")
    a.act("C1", "Начислить опыт и EV,\\nповысить уровни", "#F3EAFB")
    a.dec("D8", "Есть эволюция\\nпо уровню?")
    a.act("C2", "Анимация эволюции\\n(X — отмена до вспышки)", "#F3EAFB")
    a.dec("D9", "Есть приёмы\\nв очереди?")
    a.act("C3", "Выбрать, какой приём забыть", "#F3EAFB")
    a.act("C5", "Откачать команду,\\nвернуть к бочке", "#F3EAFB")
    a.act("C4", "Вернуться на карту", "#F3EAFB")
    a.raw("}")
    e = a.e
    e("start", "A1"); e("A1", "D1"); e("D1", "A0", "нет"); e("A0", "end"); e("D1", "A2", "да")
    e("A2", "B1"); e("B1", "D2"); e("D2", "B2", "да"); e("D2", "M1", "нет"); e("B2", "M1"); e("M1", "B3"); e("B3", "M2")
    e("M2", "B4"); e("B4", "D3")
    e("D3", "B5", "«Бой»"); e("B5", "B6"); e("B6", "B7"); e("B7", "B8"); e("B8", "B13")
    e("D3", "B9", "«Коробка»"); e("B9", "D4"); e("D4", "B10", "нет"); e("D4", "D6", "да")
    e("D3", "B11", "«Команда»"); e("B11", "B10")
    e("D3", "B12", "«Бежать»"); e("B12", "D5"); e("D5", "B10", "нет"); e("D5", "D7", "да")
    e("B10", "M3"); e("M3", "B13"); e("B13", "D6")
    e("D6", "M2", "нет", "constraint=false"); e("D6", "D7", "да")
    e("D7", "C1", "победа"); e("D7", "C6", "поймано"); e("D7", "C4", "побег"); e("D7", "C5", "поражение")
    e("C6", "D8"); e("C1", "D8"); e("D8", "C2", "да"); e("D8", "C4", "нет"); e("C2", "D9"); e("D9", "C3", "да"); e("D9", "C4", "нет"); e("C3", "C4")
    e("C5", "C4"); e("C4", "end")
    a.render("05a_activity_battle")


def save_exit():
    a = Act("act_save")
    a.start(); a.end("end")
    a.act("A1", "Игрок выбирает «В главное меню» в паузе")
    a.act("A2", "Показать вопрос:\\nСохранить и выйти / Выйти без сохранения / Отмена")
    a.dec("D1", "Выбор игрока?")
    a.act("X1", "Вернуться в игру")
    a.act("X2", "Сбросить состояние игры")
    a.dec("D2", "Слот этой сессии\\nизвестен?")
    a.act("S1", "Показать экран слотов")
    a.act("S2", "Игрок выбирает слот")
    a.dec("D3", "Слот занят?")
    a.act("S3", "Спросить: «Перезаписать?»")
    a.dec("D4", "Подтвердил?")
    a.act("W0", "Синхронизировать позицию игрока")
    a.act("W1", "Записать JSON во временный файл")
    a.act("W2", "Копия предыдущего файла в .bak")
    a.act("W3", "Заменить файл (os.replace)")
    a.dec("D5", "Ошибка записи?")
    a.act("E1", "Показать сообщение об ошибке")
    a.act("Z1", "Показать «Сохранено»")
    a.act("Z2", "Показать главное меню\\n(есть «Продолжить»)")
    e = a.e
    e("start", "A1"); e("A1", "A2"); e("A2", "D1")
    e("D1", "X1", "Отмена"); e("X1", "end")
    e("D1", "X2", "Выйти без сохранения"); e("X2", "Z2")
    e("D1", "D2", "Сохранить и выйти")
    e("D2", "W0", "да"); e("D2", "S1", "нет")
    e("S1", "S2"); e("S2", "D3"); e("D3", "S3", "да"); e("D3", "W0", "нет"); e("S3", "D4"); e("D4", "S1", "нет"); e("D4", "W0", "да")
    e("W0", "W1"); e("W1", "W2"); e("W2", "W3"); e("W3", "D5")
    e("D5", "E1", "да"); e("E1", "A2"); e("D5", "Z1", "нет"); e("Z1", "X2")
    e("Z2", "end")
    a.render("05b_activity_save_exit")


def build():
    wild_battle()
    save_exit()
