"""Загрузка и валидация контента из data/*.json. Весь контент живёт в JSON, не в коде."""
import json
import random
from pathlib import Path

from game.core import paths

DATA_DIR = paths.RESOURCES / "data"


class GameData:
    def __init__(self, folder=DATA_DIR):
        def load(name):
            with open(Path(folder) / name, encoding="utf-8") as f:
                return json.load(f)

        t = load("types.json")
        self.types = {x["id"]: x for x in t["types"]}
        self.chart = t["chart"]
        self.moves = load("moves.json")
        self.species = load("species.json")
        self.items = load("items.json")
        self.fusions = load("fusions.json")
        self.trainers = load("trainers.json")
        self.districts = load("districts.json")
        self.animations = load("animations.json")
        self.legendaries = load("legendaries.json")
        cred = paths.asset("data/credits.json") if Path(folder) == DATA_DIR else Path(folder) / "credits.json"   # рядом с .exe можно подложить свой
        with open(cred, encoding="utf-8") as f:
            self.credits = json.load(f)

    # ---- типы
    def type_mult(self, atk_type, def_types):
        if atk_type is None:
            return 1.0
        m = 1.0
        for d in def_types:
            m *= self.chart.get(atk_type, {}).get(d, 1.0)
        return m

    # ---- фабрики
    flat_stats = False      # True: все IV=15, характер нейтральный (тесты и баланс-отчёты)

    def make_creature(self, species_id, level, rng=None, iv=None, nature=None, ev=None):
        """iv: None - случайные 0..31 (у легендарных 3 характеристики по 31); число - одинаковые; словарь - свои."""
        from game.battle.creature import Creature
        return Creature.create(self, species_id, level, rng=rng, iv=iv, ev=ev, nature=nature, flat=self.flat_stats)

    def roll_encounter(self, district_id, rng=None):
        rng = rng or random
        enc = self.districts[district_id]["encounters"]
        e = rng.choices(enc, weights=[x["weight"] for x in enc])[0]
        return self.make_creature(e["species"], rng.randint(e["min"], e["max"]))

    def roll_item(self, district_id, rng=None):
        rng = rng or random
        spawns = self.districts[district_id]["item_spawns"]
        return rng.choices(spawns, weights=[x["weight"] for x in spawns])[0]["item"]

    # ---- проверка целостности (запускается в тестах)
    def validate(self):
        from game.systems.evolution_anim import make_config, validate_config
        from game.systems import credits as _credits
        errs = validate_config(make_config(self.animations.get("evolution"))) + _credits.validate(self.credits)
        for tid, row in self.chart.items():
            if tid not in self.types:
                errs.append(f"chart: неизвестный тип {tid}")
            for d in row:
                if d not in self.types:
                    errs.append(f"chart[{tid}]: неизвестный тип {d}")
        for mid, m in self.moves.items():
            if m["type"] not in self.types:
                errs.append(f"move {mid}: тип {m['type']}")
            if m["category"] not in ("physical", "special", "status"):
                errs.append(f"move {mid}: категория")
        for sid, s in self.species.items():
            for t in s["types"]:
                if t not in self.types:
                    errs.append(f"species {sid}: тип {t}")
            for lvl, mv in s["learnset"]:
                if mv not in self.moves:
                    errs.append(f"species {sid}: приём {mv}")
            for ev in s["evolutions"]:
                if ev["into"] not in self.species:
                    errs.append(f"species {sid}: эволюция в {ev['into']}")
                if ev["method"] == "item" and ev["item"] not in self.items:
                    errs.append(f"species {sid}: предмет {ev['item']}")
                if ev["method"] == "trade" and ev["partner"] not in self.species:
                    errs.append(f"species {sid}: партнёр по обмену {ev['partner']}")
                if ev["method"] not in ("level", "item", "trade"):
                    errs.append(f"species {sid}: неизвестный метод эволюции {ev['method']}")
            if not any(l == 1 for l, _ in s["learnset"]):
                errs.append(f"species {sid}: нет приёмов на 1 уровне")
        for lid, L in self.legendaries.items():
            if L.get("kind") not in ("feeder", "insomnia", "saucers", "planned"):
                errs.append(f"legendary {lid}: неизвестный kind {L.get('kind')}")
                continue
            if L["species"] not in self.species or not self.species[L["species"]].get("legendary"):
                errs.append(f"legendary {lid}: {L['species']} должно быть легендарным видом")
            if L["kind"] == "planned":
                continue
            texts = ["rumor", "intro", "caught_lines", "gone_lines", "done_lines", "away_lines"] + {"feeder": ["need_party_lines", "no_item_lines", "feed_lines", "appear_lines", "waiting_lines"],
                                                                                                                      "saucers": ["no_item_lines", "already_lines", "fill_lines", "appear_lines", "waiting_lines"],
                                                                                                                      "insomnia": ["hint_lines", "accelerate_lines", "no_effect_lines"]}[L["kind"]]
            errs += [f"legendary {lid}: нет поля {k}" for k in texts if not L.get(k)]
            if L["kind"] == "saucers":
                if L.get("item") not in self.items:
                    errs.append(f"legendary {lid}: предмет {L.get('item')}")
                if not isinstance(L.get("need"), int) or L["need"] < 1 or "default" not in L.get("fill_lines", {}):
                    errs.append(f"legendary {lid}: need >= 1 и fill_lines.default обязательны")
            elif L["kind"] == "feeder":
                if L.get("item") not in self.items:
                    errs.append(f"legendary {lid}: предмет {L.get('item')}")
                if L.get("district") not in self.districts:
                    errs.append(f"legendary {lid}: район {L.get('district')}")
                if not isinstance(L.get("need"), int) or L["need"] < 1 or "default" not in L.get("feed_lines", {}):
                    errs.append(f"legendary {lid}: need >= 1 и feed_lines.default обязательны")
            else:
                if L.get("accelerator") not in self.items:
                    errs.append(f"legendary {lid}: ускоритель {L.get('accelerator')}")
                if not 0 < L.get("hallucination_from", 0) <= L.get("accelerate_to", 0) < L.get("steps", 0):
                    errs.append(f"legendary {lid}: нужно 0 < hallucination_from <= accelerate_to < steps")
        for fid in self.fusions:
            for sp in fid["inputs"]:
                if sp not in self.species:
                    errs.append(f"fusion {fid['id']}: {sp}")
            if fid["result"] not in self.species:
                errs.append(f"fusion {fid['id']}: result")
        for tid, tr in self.trainers.items():
            for sp, _ in tr["party"]:
                if sp not in self.species:
                    errs.append(f"trainer {tid}: {sp}")
        for did, d in self.districts.items():
            if "name" not in d or not d.get("map"):
                errs.append(f"district {did}: нужны поля name и map")
            elif not paths.asset(d["map"]).exists():
                errs.append(f"district {did}: нет файла карты {d['map']}")
            for e in d["encounters"]:
                if e["species"] not in self.species:
                    errs.append(f"district {did}: {e['species']}")
                elif self.species[e["species"]].get("legendary"):
                    errs.append(f"district {did}: легендарное {e['species']} в таблице случайных встреч")
            for i in d["item_spawns"]:
                if i["item"] not in self.items:
                    errs.append(f"district {did}: item {i['item']}")
        return errs
