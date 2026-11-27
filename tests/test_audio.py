"""Тесты аудио-системы (AudioManager, шина событий, фоллбеки)."""
import unittest
from unittest.mock import MagicMock, patch

from game.core.app import App
from game.core.audio import AudioManager, MUSIC_FALLBACKS, SFX_FALLBACKS
from game.core.events import EventBus
from game.scenes.base import Scene, MessageScene
from game.scenes.world import WorldScene
from game.scenes.battle_scene import BattleScene
from game.scenes.evolution_scene import EvolutionScene
from game.scenes.title import TitleScene


class TestAudio(unittest.TestCase):
    def test_audio_init_and_fallbacks(self):
        bus = EventBus()
        app = MagicMock()
        app.events = bus

        audio = AudioManager(app)
        self.assertIn("dump", MUSIC_FALLBACKS)
        self.assertIn("crit", SFX_FALLBACKS)

        # Проверка фоллбеков
        self.assertIn("world", MUSIC_FALLBACKS["dump"])
        self.assertIn("battle", MUSIC_FALLBACKS["battle_wild"])
        self.assertIn("hit", SFX_FALLBACKS["crit"])

    def test_volume_and_mute(self):
        audio = AudioManager()
        audio.set_music_volume(0.5)
        self.assertEqual(audio.music_volume, 0.5)
        audio.set_sfx_volume(0.9)
        self.assertEqual(audio.sfx_volume, 0.9)

        # Clamping
        audio.set_music_volume(2.5)
        self.assertEqual(audio.music_volume, 1.0)
        audio.set_music_volume(-0.5)
        self.assertEqual(audio.music_volume, 0.0)

        audio.toggle_music()
        self.assertFalse(audio.music_enabled)
        audio.toggle_music()
        self.assertTrue(audio.music_enabled)

    def test_event_bindings(self):
        bus = EventBus()
        app = MagicMock()
        app.events = bus

        audio = AudioManager(app)
        # Mock play_sfx and play_music
        audio.play_sfx = MagicMock()
        audio.play_music = MagicMock()

        # UI events
        bus.emit("ui_move")
        audio.play_sfx.assert_called_with("ui_move")

        bus.emit("ui_select")
        audio.play_sfx.assert_called_with("ui_select")

        bus.emit("ui_cancel")
        audio.play_sfx.assert_called_with("ui_cancel")

        bus.emit("dialog_next")
        audio.play_sfx.assert_called_with("dialog_next")

        # World events
        bus.emit("item_found", item="bread")
        audio.play_sfx.assert_called_with("item_found")

        bus.emit("heal")
        audio.play_sfx.assert_called_with("heal")

        bus.emit("bump")
        audio.play_sfx.assert_called_with("bump")

        bus.emit("map_changed", district="dump")
        audio.play_music.assert_called_with("dump")

        # Battle events
        bus.emit("battle_hit")
        audio.play_sfx.assert_called_with("hit")

        bus.emit("battle_crit")
        audio.play_sfx.assert_called_with("crit")

        bus.emit("box_throw")
        audio.play_sfx.assert_called_with("box_throw")

        bus.emit("catch_success")
        audio.play_sfx.assert_called_with("catch_success")

        bus.emit("battle_flee")
        audio.play_sfx.assert_called_with("run")

        bus.emit("battle_victory")
        audio.play_music.assert_called_with("victory", loop=False)

    def test_step_cycling(self):
        bus = EventBus()
        app = MagicMock()
        app.events = bus

        audio = AudioManager(app)
        audio.play_sfx = MagicMock()

        # Проверяем, что подряд идущие вызовы step чередуют step, step1, step2, step3, step4, step
        expected = ["step", "step1", "step2", "step3", "step4", "step", "step1"]
        calls = []
        for _ in range(len(expected)):
            bus.emit("step")
            calls.append(audio.play_sfx.call_args[0][0])
        self.assertEqual(calls, expected)

    def test_update_scene_music(self):
        audio = AudioManager()
        audio.play_music = MagicMock()

        # Title
        title = MagicMock()
        title.__class__.__name__ = "TitleScene"
        title.is_title = True
        audio.update_scene_music(title)
        audio.play_music.assert_called_with("title")

        # World
        world = MagicMock()
        world.is_world = True
        world.district = "dump"
        audio.update_scene_music(world)
        audio.play_music.assert_called_with("dump")

        # Battle wild
        battle_scene = MagicMock()
        battle_scene.is_battle = True
        battle_scene.b = MagicMock()
        battle_scene.b.wild = True
        audio.update_scene_music(battle_scene)
        audio.play_music.assert_called_with("battle_wild")

        # Battle trainer
        battle_scene.b.wild = False
        battle_scene.b.enemy_name = "Трамп Петя"
        audio.update_scene_music(battle_scene)
        audio.play_music.assert_called_with("battle_trainer")

        # Battle leader
        battle_scene.b.enemy_name = "Бомжлидер района"
        audio.update_scene_music(battle_scene)
        audio.play_music.assert_called_with("battle_leader")

        # Evolution
        evo = MagicMock()
        evo.is_evolution = True
        audio.update_scene_music(evo)
        audio.play_music.assert_called_with("evolution")


if __name__ == "__main__":
    unittest.main()
