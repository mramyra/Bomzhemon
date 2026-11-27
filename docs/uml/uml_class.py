from uml_common import HEAD, class_box, dot_render, esc

GEN = 'arrowhead=empty, color="#333333"'
COMP = 'dir=back, arrowtail=diamond, arrowhead=none'
AGG = 'dir=back, arrowtail=odiamond, arrowhead=none'
ASSOC = 'arrowhead=vee'
DEP = 'style=dashed, arrowhead=vee'


def node(nid, label, **kw):
    extra = "".join(f', {k}="{v}"' for k, v in kw.items())
    return f"{nid} [shape=plain, label={label}{extra}];"


def scenes():
    s = ["digraph classes_scenes {", "rankdir=LR; nodesep=0.18; ranksep=0.9; splines=true;", HEAD]
    s.append(node("App", class_box("App", [
        "+window: Surface", "+canvas: Surface (480x320)", "+data: GameData", "+state: PlayerState", "+stack: list[Scene]", "+events: EventBus",
        "+held: set[str]", "+fullscreen: bool", "+integer_scale: bool"], [
        "+push(scene)", "+pop()", "+replace(scene)", "+run()", "+quit()", "+toggle_fullscreen()"], fill="#E8F4FF")))
    s.append(node("Scene", class_box("Scene", ["+app: App", "+transparent: bool", "+blocks_console: bool"], ["+handle(action)", "+update(dt)", "+draw(surf)"], abstract=True, fill="#F2F2F2")))
    s.append(node("GameData", class_box("GameData", ["+species, moves, items", "+districts, trainers", "+legendaries, animations"], ["+make_creature()", "+roll_encounter()"], fill="#E8F4FF")))
    s.append(node("PlayerState", class_box("PlayerState", ["+party, storage", "+bag, money, badges", "+flags, pos, slot"], ["+add_creature()", "+heal_party()"], fill="#E8F4FF")))
    s.append(node("EventBus", class_box("EventBus", ["-_handlers: dict"], ["+on(name, fn)", "+off(name, fn)", "+emit(name, **kw)"], fill="#E8F4FF")))
    groups = {
        "Меню и сессия": [
            ("TitleScene", ["-items, latest"], ["+handle()", "-_rebuild()"]),
            ("StarterScene", ["-menu: Menu"], ["+handle()"]),
            ("SlotScene", ["-mode: 'save'|'load'", "-rows"], ["+handle()"]),
            ("SettingsScene", ["-menu: Menu"], ["+handle()"]),
            ("HubScene", ["-items"], ["+handle()"]),
        ],
        "Мир": [
            ("WorldScene", ["+district: str", "+map: MapData", "+x, y: int", "+items, mirages"], ["+travel()", "+teleport()", "+sync_pos()"]),
            ("PauseScene", ["+world: WorldScene"], ["+handle()"]),
            ("TransitionScene", ["+on_mid: callable"], ["+update()"]),
        ],
        "Бой": [
            ("BattleScene", ["+b: Battle", "+phase: str", "-queue: list", "+lead_pending: bool"], ["-_next()", "-_submit(action)"]),
            ("LeadSelectScene", ["+on_pick: callable"], ["+handle()"]),
            ("EvolutionScene", ["+timeline: Timeline", "+cancellable: bool"], ["+update()", "-_commit()"]),
            ("LearnMoveScene", ["+c: Creature", "+mid: str"], ["+handle()"]),
        ],
        "Экраны управления": [
            ("PartyScene", ["-mode: str"], ["+handle()"]),
            ("CreatureScene", ["+idx, page: int"], ["+handle()"]),
            ("PCScene", ["+zone, page: int", "+held: tuple"], ["+handle()"]),
            ("BagScene", ["-inv: list"], ["+use(item, c)"]),
            ("DexScene", ["-ids: list"], ["+handle()"]),
            ("CraftScene", ["-avail: set"], ["+handle()"]),
            ("TradeScene", ["-rows, opt"], ["+handle()"]),
        ],
        "Служебные": [
            ("MessageScene", ["+lines: list[str]", "+on_done: callable"], ["+handle()"]),
            ("ChoiceScene", ["+opts: list[str]", "+cb: callable"], ["+handle()"]),
            ("ConsoleScene", ["+con: Console", "+line: str"], ["+on_key(event)"]),
        ],
    }
    for gi, (title, items) in enumerate(groups.items()):
        s.append(f'subgraph cluster_{gi} {{ label="{title}"; style="rounded,dashed"; color="#999999"; fontsize=12; margin=10;')
        for name, a, m in items:
            s.append(node(name, class_box(name, a, m)))
        s.append("}")
    for items in groups.values():
        for name, _, _ in items:
            s.append(f"Scene -> {name} [{GEN}];")
    s.append(f'App -> Scene [{AGG}, taillabel="1", headlabel="*", label="stack", labeldistance=1.4];')
    s.append(f'App -> GameData [{ASSOC}, label="data"];')
    s.append(f'App -> PlayerState [{ASSOC}, label="state 0..1"];')
    s.append(f'App -> EventBus [{COMP}, label="events"];')
    s.append("}")
    dot_render("02a_class_scenes", "\n".join(s))


def domain():
    s = ["digraph classes_domain {", "rankdir=LR; nodesep=0.35; ranksep=1.0; splines=true;", HEAD]
    s.append(node("GameData", class_box("GameData", [
        "+types: dict", "+chart: dict", "+moves: dict", "+species: dict", "+items: dict", "+fusions: list", "+trainers: dict", "+districts: dict",
        "+animations: dict", "+legendaries: dict", "+flat_stats: bool"], [
        "+type_mult(att, def_types): float", "+make_creature(id, level, ...): Creature", "+roll_encounter(district): Creature", "+roll_item(district): str", "+validate(): list"], fill="#E8F4FF")))
    s.append(node("Species", class_box("Species", ["+name: str", "+types: list[str]", "+base: dict (6 статов)", "+catch_rate: int", "+base_exp: int", "+learnset: list", "+evolutions: list",
                                                   "+ev_yield: dict", "+legendary: bool"], stereo="данные JSON", fill="#EFEFEF")))
    s.append(node("Move", class_box("Move", ["+name, type: str", "+category: str", "+power, accuracy, pp: int", "+priority: int", "+effect: dict"], stereo="данные JSON", fill="#EFEFEF")))
    s.append(node("Trainer", class_box("Trainer", ["+name, class: str", "+party: list", "+iv, reward: int", "+badge: str"], stereo="данные JSON", fill="#EFEFEF")))
    s.append(node("District", class_box("District", ["+name, map: str", "+encounters: list", "+item_spawns: list"], stereo="данные JSON", fill="#EFEFEF")))
    s.append(node("Creature", class_box("Creature", [
        "+species_id: str", "+species: Species", "+level, exp: int", "+hp, max_hp: int", "+status: str", "+nickname: str", "+iv: dict (0..31)", "+ev: dict (0..252)", "+nature: str",
        "+moves: list[{id, pp}]", "+pending_moves: list", "+declined_evolution_level: int"], [
        "+create(data, id, level): Creature", "+stat(key): int", "+value(key): int", "+recalc()", "+level_up()", "+gain_ev(amounts): bool", "+learn(data, move): bool",
        "+exp_progress(): tuple", "+heal_full()", "+to_dict() / from_dict()"], fill="#FFF8DC")))
    s.append(node("PlayerState", class_box("PlayerState", [
        "+party: list[Creature] (1..6)", "+storage: list[Creature] (ПК)", "+bag: dict[str, int]", "+money: int", "+badges: list", "+seen, caught, defeated: set",
        "+pos: dict {map, x, y}", "+flags: dict", "+seed: int", "+slot: int", "+play_seconds: float"], [
        "+add_creature(c): str", "+add_item(id, n)", "+heal_party()", "+has_usable(): bool", "+to_dict() / from_dict()"], fill="#FFF8DC")))
    s.append(node("Battle", class_box("Battle", [
        "+data: GameData", "+player, enemy: Side", "+wild, can_run: bool", "+bag: dict", "+over: bool", "+result: str", "+awaiting_switch: bool", "+caught: Creature", "+turn: int"], [
        "+start_enemy(): list", "+start_player(lead): list", "+submit(action): list[event]", "+ai_pick(side): action", "+snapshot(side): dict", "+usable_slots(side): list"], fill="#FFF8DC")))
    s.append(node("Side", class_box("Side", ["+name: str", "+party: list[Creature]", "+active: int", "+stages: dict (-6..+6)", "+confused: int", "+flinch: bool"], ["+mon: Creature", "+reset()", "+alive(): list"], fill="#FFF8DC")))
    s.append(node("MapData", class_box("MapData", ["+w, h, tw, th: int", "+layers: dict", "+tile_props: dict", "+objects: list[MapObject]", "+tileset: dict"], [
        "+load(path): MapData", "+gid(x, y): int", "+prop(x, y, name): bool", "+blocked(x, y): bool", "+exit_at(x, y)", "+spawn(name)", "+objects_of(*types)", "+start(): tuple", "+reachable(): set"], fill="#E9F7E9")))
    s.append(node("MapObject", class_box("MapObject", ["+id, name, type: str", "+x, y: int (клетки)", "+props: dict"], ["+blocking: bool"], fill="#E9F7E9")))
    s.append(f'GameData -> Species [{COMP}, taillabel="1", headlabel="48"];')
    s.append(f'GameData -> Move [{COMP}, taillabel="1", headlabel="51"];')
    s.append(f'GameData -> Trainer [{COMP}, taillabel="1", headlabel="*"];')
    s.append(f'GameData -> District [{COMP}, taillabel="1", headlabel="2"];')
    s.append(f'Creature -> Species [{ASSOC}, taillabel="*", headlabel="1", label="вид"];')
    s.append(f'Creature -> Move [{DEP}, label="moves[].id"];')
    s.append(f'PlayerState -> Creature [{AGG}, taillabel="1", headlabel="0..6", label="party"];')
    s.append(f'PlayerState -> Creature [{AGG}, taillabel="1", headlabel="*", label="storage (ПК)"];')
    s.append(f'Battle -> Side [{COMP}, taillabel="1", headlabel="2", label="player / enemy"];')
    s.append(f'Side -> Creature [{AGG}, taillabel="1", headlabel="1..6", label="party"];')
    s.append(f'Battle -> GameData [{DEP}, label="использует"];')
    s.append(f'District -> MapData [{DEP}, label="map (.tmj)"];')
    s.append(f'MapData -> MapObject [{COMP}, taillabel="1", headlabel="*"];')
    s.append("}")
    dot_render("02b_class_domain", "\n".join(s))


def subsystems():
    s = ["digraph classes_sub {", "rankdir=LR; nodesep=0.3; ranksep=1.1; splines=true;", HEAD]
    mods = {
        "Ev": ("evolution", ["level_evolution(c)", "pending_level_evolution(c)", "item_evolution(c, item)", "trade_evolution(c, species)", "evolve(data, c, into)", "apply(data, state, c, into)"]),
        "Fu": ("fusion", ["available(data, state)", "craft(data, state, id)"]),
        "Tr": ("trade", ["options_for(data, species)", "tradable(data, state)", "execute(data, state, give, ...)"]),
        "Pc": ("pc", ["get(state, loc)", "move(state, src, dst)", "deposit() / withdraw()", "release(state, loc)", "sort_box(data, state, mode)"]),
        "Lg": ("legendary", ["feed() / fill()", "step_awake(data, state)", "rest(data, state)", "use_ritual_item()", "finish_encounter()"]),
        "Sv": ("save", ["save(state, slot)", "load(data, slot)", "list_slots() / latest_slot()", "autosave(state)", "check_compat(raw, data)"]),
        "Lv": ("leveling", ["apply_exp(data, c, amount)"]),
        "Mv": ("moveset", ["swap_moves(c, i, j)", "learn_move(data, c, id, slot)", "describe_move(data, id)"]),
        "St": ("stats", ["calc_hp() / calc_other()", "NATURES (25)", "roll_ivs() / roll_nature()", "ev_yield(species)"]),
        "An": ("evolution_anim", ["Timeline", "Particles", "flicker_show_new()"]),
    }
    s.append("subgraph cluster_sys { label=\"Пакет game.systems и game.battle.stats (логика без pygame)\"; labelloc=b; style=\"rounded\"; color=\"#777777\"; fontsize=12; margin=14;")
    for nid, (name, fns) in mods.items():
        s.append(node(nid, class_box(name, [], ["+" + f for f in fns], stereo="utility", fill="#F3EAFB")))
    s.append("}")
    s.append(node("Bt", class_box("Battle", ["…"], ["+submit(action)"], fill="#FFF8DC")))
    s.append(node("Cr", class_box("Creature", ["…"], ["+gain_ev()", "+level_up()"], fill="#FFF8DC")))
    s.append(node("Fl", class_box("flow", [], ["+start_wild()", "+start_trainer()", "+after_battle()"], stereo="module scenes", fill="#E8F4FF")))
    s.append(node("Ws", class_box("WorldScene", ["…"], ["+update()"], fill="#E8F4FF")))
    s.append(node("Ex", class_box("exit_flow", [], ["+ask_exit()", "+request_quit()"], stereo="module scenes", fill="#E8F4FF")))
    s.append(node("Eb", class_box("EventBus", ["…"], ["+emit()"], fill="#E8F4FF")))
    d = lambda a, b, lab="": s.append(f'{a} -> {b} [{DEP}' + (f', label="{lab}"' if lab else "") + "];")
    d("Bt", "Lv"); d("Bt", "St"); d("Lv", "Cr"); d("Cr", "St")
    d("Fl", "Bt", "создаёт"); d("Fl", "Ev", "эволюции после боя"); d("Fl", "Mv", "очередь приёмов")
    d("Ws", "Lg", "шаги, ритуалы"); d("Ws", "Fl"); d("Ws", "Sv", "автосохранение"); d("Ex", "Sv")
    d("Tr", "Ev")
    s.append('Note [shape=note, style=filled, fillcolor="#FFFFC8", fontsize=10, label="Модули evolution, fusion, trade, pc,\\nmoveset, legendary не хранят состояние:\\nони получают Creature и PlayerState\\nаргументами и изменяют их."];')
    s.append('Note -> Ev [style=dotted, arrowhead=none];')
    d("An", "Eb", "события звука")
    s.append("}")
    dot_render("02c_class_subsystems", "\n".join(s))


def build():
    scenes()
    domain()
    subsystems()
