"""Аудио-менеджер игры: фоновая музыка и звуковые эффекты (SFX).

Работает через pygame.mixer и подписывается на шину событий (app.events).
Безопасен к отсутствию звуковых файлов или аудиоустройств (тихий fallback без падений).
"""
import sys
from pathlib import Path
import pygame
import random
from game.core import paths

# Таблица подмен (fallback), если конкретный трек или звук ещё не добавлен
MUSIC_FALLBACKS = {
    "credits": ["title"],
    "dump": ["world"],
    "vokzal": ["world"],
    "battle_wild": ["battle"],
    "battle_trainer": ["battle"],
    "battle_leader": ["battle_trainer", "battle"],
}

SFX_FALLBACKS = {
    "crit": ["hit"],
    "effective": ["hit"],
    "not_effective": ["hit"],
    "box_shake": ["ui_move"],
    "evo_sparkle": ["ui_move"],
}

AUDIO_EXTENSIONS = (".ogg", ".wav", ".mp3")


class AudioManager:
    """Управление звуком: загрузка, кеширование, проигрывание и реакция на события."""

    def __init__(self, app=None):
        self.app = app
        self.enabled = False
        self.music_enabled = True
        self.sfx_enabled = True
        self.music_volume = 0.2
        self.sfx_volume = 0.8
        self.current_music = None
        self._sfx_cache = {}
        self._step_sounds = ["step", "step1", "step2", "step3", "step4"]
        self._step_index = 0

        self._init_mixer()
        if app and getattr(app, "events", None):
            self.bind_events(app.events)

    def _init_mixer(self):
        """Инициализация pygame.mixer с низколатентным буфером."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.enabled = True
        except Exception as e:
            # Если нет аудиокарты (например в контейнере/тестах) - игра продолжает работать без звука
            self.enabled = False

    # ------------------------------------------------------------ Поиск файлов
    def find_file(self, folder, name):
        """Ищет файл в assets/audio/<folder>/<name>.<ext>."""
        p_name = Path(name)
        # Если расширение уже передано
        if p_name.suffix.lower() in AUDIO_EXTENSIONS:
            rel = Path("assets/audio") / folder / name
            found = paths.asset(rel)
            return found if found.is_file() else None

        # Перебираем поддерживаемые расширения (.ogg, .wav, .mp3)
        for ext in AUDIO_EXTENSIONS:
            rel = Path("assets/audio") / folder / f"{name}{ext}"
            found = paths.asset(rel)
            if found.is_file():
                return found
        return None

    def _resolve_music_path(self, name):
        """Находит путь к музыке с учётом таблицы фоллбеков."""
        path = self.find_file("music", name)
        if path:
            return path
        for alt in MUSIC_FALLBACKS.get(name, []):
            path = self.find_file("music", alt)
            if path:
                return path
        return None

    def _resolve_sfx_path(self, name):
        """Находит путь к звуковому эффекту с учётом фоллбеков."""
        path = self.find_file("sfx", name)
        if path:
            return path
        for alt in SFX_FALLBACKS.get(name, []):
            path = self.find_file("sfx", alt)
            if path:
                return path
        return None

    # ------------------------------------------------------------ Фоновая музыка (BGM)
    def play_music(self, name, loop=True, fade_ms=300):
        """Запустить трек по имени. Если он уже играет - ничего не делаем."""
        if not self.enabled or not self.music_enabled or not name:
            return

        if self.current_music == name and pygame.mixer.music.get_busy():
            return

        path = self._resolve_music_path(name)
        if not path:
            # Трек не найден: не падаем, просто глушим текущий
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.fadeout(fade_ms)
            self.current_music = name
            return

        try:
            if pygame.mixer.music.get_busy() and fade_ms > 0:
                pygame.mixer.music.fadeout(fade_ms)
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(self.music_volume)
            loops = -1 if loop else 0
            if fade_ms > 0:
                pygame.mixer.music.play(loops=loops, fade_ms=fade_ms)
            else:
                pygame.mixer.music.play(loops=loops)
            self.current_music = name
        except Exception:
            self.current_music = None

    def stop_music(self, fade_ms=300):
        """Остановить фоновую музыку."""
        if not self.enabled:
            return
        try:
            if pygame.mixer.music.get_busy():
                if fade_ms > 0:
                    pygame.mixer.music.fadeout(fade_ms)
                else:
                    pygame.mixer.music.stop()
        except Exception:
            pass
        self.current_music = None

    def pause_music(self):
        if self.enabled:
            try:
                pygame.mixer.music.pause()
            except Exception:
                pass

    def unpause_music(self):
        if self.enabled and self.music_enabled:
            try:
                pygame.mixer.music.unpause()
            except Exception:
                pass

    # ------------------------------------------------------------ Звуковые эффекты (SFX)
    def play_step(self, volume=None):
        """Проигрывает очередной звук шага, циклически чередуя step, step1..step4."""
        name = self._step_sounds[self._step_index % len(self._step_sounds)]
        self._step_index = random.randint(0,4)
        return self.play_sfx(name, volume=volume, _is_step=True)

    def play_sfx(self, name, volume=None, _is_step=False):
        """Воспроизвести короткий звуковой эффект."""
        if not self.enabled or not self.sfx_enabled or not name:
            return None

        if name == "step" and not _is_step:
            return self.play_step(volume=volume)

        sound = self._get_sfx(name)
        if not sound:
            return None

        try:
            vol = self.sfx_volume if volume is None else (self.sfx_volume * volume)
            sound.set_volume(max(0.0, min(1.0, vol)))
            return sound.play()
        except Exception:
            return None

    def stop_sfx(self, name):
        """Остановить воспроизведение конкретного звукового эффекта."""
        if not self.enabled or not name:
            return
        sound = self._sfx_cache.get(name)
        if sound:
            try:
                sound.stop()
            except Exception:
                pass

    def _get_sfx(self, name):
        """Загрузка звукового эффекта с кешированием в памяти."""
        if name in self._sfx_cache:
            return self._sfx_cache[name]

        path = self._resolve_sfx_path(name)
        if not path:
            return None

        try:
            sound = pygame.mixer.Sound(str(path))
            self._sfx_cache[name] = sound
            return sound
        except Exception:
            return None

    # ------------------------------------------------------------ Настройки громкости
    def set_music_volume(self, val):
        self.music_volume = max(0.0, min(1.0, float(val)))
        if self.enabled:
            try:
                pygame.mixer.music.set_volume(self.music_volume)
            except Exception:
                pass

    def set_sfx_volume(self, val):
        self.sfx_volume = max(0.0, min(1.0, float(val)))

    def toggle_music(self):
        self.music_enabled = not self.music_enabled
        if not self.music_enabled:
            self.stop_music()

    def toggle_sfx(self):
        self.sfx_enabled = not self.sfx_enabled

    # ------------------------------------------------------------ Автопереключение музыки сцен
    def update_scene_music(self, scene):
        """Переключает фоновую музыку при смене активной сцены."""
        if not scene or not self.music_enabled:
            return

        # Если сцена явно задаёт трек:
        custom = getattr(scene, "scene_music", None)
        if isinstance(custom, str) and custom:
            self.play_music(custom)
            return

        # Проверяем тип сцены:
        if getattr(scene, "is_title", False) is True or scene.__class__.__name__ == "TitleScene":
            self.play_music("title")
        elif getattr(scene, "is_world", False) is True or scene.__class__.__name__ == "WorldScene":
            district = getattr(scene, "district", "dump")
            self.play_music(district if isinstance(district, str) else "world")
        elif getattr(scene, "is_battle", False) is True or scene.__class__.__name__ == "BattleScene":
            battle = getattr(scene, "b", None)
            if battle:
                if getattr(battle, "wild", True) is True:
                    self.play_music("battle_wild")
                else:
                    enemy = getattr(battle, "enemy_name", "")
                    if isinstance(enemy, str) and any(w in enemy.lower() for w in ("лидер", "главарь", "босс", "leader")):
                        self.play_music("battle_leader")
                    else:
                        self.play_music("battle_trainer")
            else:
                self.play_music("battle")
        elif getattr(scene, "is_evolution", False) is True or scene.__class__.__name__ == "EvolutionScene":
            self.play_music("evolution")

    # ------------------------------------------------------------ Подписка на события шины
    def bind_events(self, bus):
        # UI
        bus.on("ui_move", lambda **kw: self.play_sfx("ui_move"))
        bus.on("ui_select", lambda **kw: self.play_sfx("ui_select"))
        bus.on("ui_cancel", lambda **kw: self.play_sfx("ui_cancel"))
        bus.on("dialog_next", lambda **kw: self.play_sfx("dialog_next"))

        # Мир и взаимодействия
        bus.on("step", lambda **kw: self.play_step())
        bus.on("bump", lambda **kw: self.play_sfx("bump"))
        bus.on("item_found", lambda **kw: self.play_sfx("item_found"))
        bus.on("heal", lambda **kw: self.play_sfx("heal"))
        bus.on("save_game", lambda **kw: self.play_sfx("save"))
        bus.on("badge_obtained", lambda **kw: self.play_sfx("badge"))
        bus.on("pc_open", lambda **kw: self.play_sfx("pc_open"))
        bus.on("district_change", lambda district, **kw: self.play_music(district))
        bus.on("map_changed", lambda district, **kw: self.play_music(district))

        # Бой
        bus.on("battle_start", self._on_battle_start)
        bus.on("battle_hit", lambda **kw: self.play_sfx("hit"))
        bus.on("battle_crit", lambda **kw: self.play_sfx("crit"))
        bus.on("battle_super_effective", lambda **kw: self.play_sfx("effective"))
        bus.on("battle_not_effective", lambda **kw: self.play_sfx("not_effective"))
        bus.on("battle_miss", lambda **kw: self.play_sfx("miss"))
        bus.on("battle_heal", lambda **kw: self.play_sfx("heal"))
        bus.on("battle_faint", lambda **kw: self.play_sfx("faint"))
        bus.on("battle_switch", lambda **kw: self.play_sfx("switch"))
        bus.on("battle_flee", lambda **kw: self.play_sfx("run"))
        bus.on("box_throw", lambda **kw: self.play_sfx("box_throw"))
        bus.on("box_shake", lambda **kw: self.play_sfx("box_shake"))
        bus.on("catch_success", lambda **kw: self.play_sfx("catch_success"))
        bus.on("catch_fail", lambda **kw: (self.stop_sfx("box_shake"), self.play_sfx("catch_fail")))
        bus.on("level_up", lambda **kw: self.play_sfx("level_up"))
        bus.on("battle_victory", lambda **kw: self.play_music("victory", loop=False))
        bus.on("battle_defeat", lambda **kw: self.play_music("defeat", loop=False))

        # Эволюция
        bus.on("evolution_start", lambda **kw: self.play_music("evolution", loop=True))
        bus.on("evolution_flicker", lambda **kw: self.play_sfx("evo_sparkle"))
        bus.on("evolution_burst", lambda **kw: self.play_sfx("evo_burst"))
        bus.on("evolution_reveal", lambda **kw: self.play_sfx("evo_reveal"))
        bus.on("evolution_cancelled", lambda **kw: self.play_sfx("evo_cancel"))
        bus.on("evolution_done", lambda **kw: self.play_sfx("evo_done"))

        # Прямые команды через шину
        bus.on("play_sfx", lambda name, **kw: self.play_sfx(name, kw.get("volume")))
        bus.on("stop_sfx", lambda name, **kw: self.stop_sfx(name))
        bus.on("play_music", lambda name, **kw: self.play_music(name, kw.get("loop", True), kw.get("fade_ms", 300)))
        bus.on("stop_music", lambda **kw: self.stop_music(kw.get("fade_ms", 300)))

    def _on_battle_start(self, wild=True, enemy_name=None, **kw):
        self.play_sfx("battle_start")
        if wild:
            self.play_music("battle_wild")
        else:
            name = (enemy_name or "").lower()
            if any(w in name for w in ("лидер", "главарь", "босс", "leader")):
                self.play_music("battle_leader")
            else:
                self.play_music("battle_trainer")
