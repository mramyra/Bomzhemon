from uml_common import mmd_render

ENCOUNTER = """sequenceDiagram
    autonumber
    actor P as Игрок
    participant App as App
    participant W as WorldScene
    participant LG as legendary
    participant F as flow
    participant D as GameData
    participant BS as BattleScene
    participant B as Battle
    participant LS as LeadSelectScene
    P->>App: зажата стрелка (KEYDOWN)
    App->>W: update(dt)
    W->>W: пройти клетку, затем _arrive()
    W->>LG: step_awake(data, state)
    LG-->>W: события (пусто, подсказка или призыв)
    alt тайл встреч и random меньше 0.12
        W->>F: start_wild(app, район, on_finish)
        F->>D: roll_encounter(район)
        D-->>F: дикий Creature
        F->>B: создать Battle(party, [дикий], wild=True)
        F->>BS: app.push(BattleScene(battle))
        BS->>B: start_enemy()
        B-->>BS: события (msg, switch_in врага)
        BS-->>P: «Из кустов вылез дикий …!»
        P->>BS: Z (дальше)
        opt живых бойцов больше одного
            BS->>LS: app.push(LeadSelectScene)
            LS-->>P: окно «Кого выпустить первым?»
            P->>LS: стрелки вверх/вниз, Z
            LS-->>BS: on_pick(индекс)
        end
        BS->>B: start_player(индекс)
        B-->>BS: события (switch_in бойца, «Вперёд, …!»)
        BS-->>P: экран боя и меню действий
    end
"""

TURN = """sequenceDiagram
    autonumber
    actor P as Игрок
    participant BS as BattleScene
    participant B as Battle
    participant AI as ai_pick
    participant LV as leveling
    participant F as flow
    participant EV as EvolutionScene
    P->>BS: Z на «Бой», выбор приёма
    BS->>B: submit(move, слот)
    B->>AI: ai_pick(enemy)
    AI-->>B: действие врага
    B->>B: упорядочить по приоритету и скорости
    loop для каждого из двух действий
        B->>B: _use_move: статус, точность, расчёт урона (тип, STAB)
        B->>B: _damage, событие hp
        alt цель вырублена
            B->>LV: apply_exp и gain_ev победителю
            LV-->>B: новые уровни и приёмы
        end
    end
    B->>B: _end_of_turn (яд, ожог)
    B-->>BS: список событий
    loop пока есть события
        BS->>BS: _next(): сообщение ждёт Z, hp анимируется
        BS-->>P: draw() кадр
    end
    alt бой окончен
        BS->>F: on_done(result)
        F->>F: after_battle: пойманный, деньги, значок
        F->>EV: evolve_chain (если есть эволюция по уровню)
        EV-->>P: анимация эволюции
        EV-->>F: on_done(evolved)
        F-->>P: возврат на карту
    end
"""

SAVE = """sequenceDiagram
    autonumber
    actor P as Игрок
    participant PS as PauseScene
    participant SL as SlotScene
    participant CH as ChoiceScene
    participant W as WorldScene
    participant SV as save
    participant FS as Файловая система
    participant T as TitleScene
    P->>PS: X, пункт «Сохранить»
    PS->>SL: push(SlotScene, mode=save)
    SL->>SV: list_slots(data)
    SV->>FS: прочитать slot*.json
    FS-->>SV: метаданные
    SV-->>SL: слоты (дата, команда, локация)
    SL-->>P: список слотов
    P->>SL: выбрать слот, Z
    opt слот занят
        SL->>CH: «Перезаписать?»
        CH-->>SL: выбор игрока
    end
    SL->>W: sync_pos()
    SL->>SV: save(state, слот)
    SV->>FS: записать временный .tmp
    SV->>FS: копия старого файла в .bak
    SV->>FS: заменить .json (os.replace)
    FS-->>SV: готово
    SV-->>SL: state.slot = слот
    SL-->>P: сообщение «Сохранено»
    P->>PS: пункт «В главное меню»
    PS->>T: go_title(app)
    T->>SV: list_slots(), latest_slot()
    T-->>P: меню с пунктом «Продолжить»
"""


def build():
    mmd_render("06a_sequence_encounter", ENCOUNTER, 1800)
    mmd_render("06b_sequence_battle_turn", TURN, 1800)
    mmd_render("06c_sequence_save", SAVE, 1800)
