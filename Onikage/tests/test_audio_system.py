import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.art.audio import manager as manager_module
from onikage.art.audio.manager import (
    AMBIENCE_ACCENTS,
    AMBIENCE_LOOPS,
    MUSIC_FILES,
    SOUND_FILES,
    AudioManager,
)
from onikage.art.audio.settings import (
    DEFAULT_AUDIO_SETTINGS,
    AudioSettings,
    AudioSettingsStore,
)
from onikage.campaign import CampaignProgress
from onikage.combat import RealtimeCombat
from onikage.enemy import Enemy
from onikage.encounters import SPAWN_BY_ID, EncounterDirector
from onikage.game import Game
from onikage.game_state import GameManager, GameState
from onikage.main_menu import MainMenu
from onikage.masks import MaskType
from onikage.player import Player
from onikage.quests import QuestLog
from onikage.village import VillageWorld

AUDIO_ROOT = manager_module.AUDIO_ROOT
REGIONS = (
    "kagehama_village", "burning_village", "drowned_temple",
    "cedar_forest", "kurogane_castle", "realm_between_worlds",
)


def advance(audio, seconds, step=1 / 60):
    for _ in range(int(seconds / step)):
        audio.update(step)


class AudioTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((1280, 720))

    MIXER_STEP = 1 / 128  # SDL_mixer stores volumes as 0-128, so values are quantised

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = AudioSettingsStore(Path(self.tmp.name) / "audio.json")
        self.audio = AudioManager(store=self.store)

    def assert_volume(self, actual, expected) -> None:
        self.assertAlmostEqual(actual, expected, delta=self.MIXER_STEP)

    def tearDown(self):
        self.audio.shutdown()
        self.tmp.cleanup()

    def make_game(self):
        game = Game.__new__(Game)
        game.menu = MainMenu()
        game.audio = self.audio
        game.player = Player(0, 0)
        game.world = VillageWorld()
        game.campaign = CampaignProgress()
        game.combat = None
        game.state_manager = GameManager()
        game.state_manager.on_change = game._refresh_audio_scene
        game.encounter_director = EncounterDirector()
        game.quest_log = QuestLog()
        game.notice = ""
        game.notice_time = 0.0
        game.visual_time = 0.0
        game.play_seconds = 0.0
        game._autosave_elapsed = 0.0
        game._slash_seen_attack = None
        game._dragging_slider = None
        game.camera = pygame.Vector2()
        game.fullscreen = False
        game.screen = pygame.Surface((1280, 720))
        game._camera_target = Mock(return_value=pygame.Vector2(0, 0))
        game._save_progress = Mock(return_value=True)
        game._update_autosave = Mock()
        game._refresh_quest_guidance = Mock()
        game._refresh_audio_scene()
        return game

    def enter_combat(self, game):
        enemy = Enemy(game.player.rect.centerx + 50, game.player.rect.centery)
        game.combat = RealtimeCombat(game.player, enemy)
        game.combat.target_assist.enabled = False
        return enemy


# ------------------------------------------------------------ assets and manifest

class AudioAssetTests(AudioTestCase):
    def test_manifest_lists_every_audio_file_and_every_file_exists(self):
        manifest = json.loads((AUDIO_ROOT / "manifest.json").read_text(encoding="utf-8"))
        listed = {entry["path"] for entry in manifest["files"]}
        on_disk = {
            path.relative_to(AUDIO_ROOT).as_posix()
            for path in AUDIO_ROOT.rglob("*")
            if path.suffix in (".ogg", ".mp3", ".wav")
        }
        self.assertEqual(listed, on_disk)
        for entry in manifest["files"]:
            self.assertTrue((AUDIO_ROOT / entry["path"]).is_file(), entry["path"])
            self.assertTrue(entry["license"] and entry["source"] and entry["original"])

    def test_license_documents_are_bundled(self):
        licenses = AUDIO_ROOT / "licenses"
        self.assertTrue((licenses / "Kenney_RPG_Audio_LICENSE.txt").is_file())
        self.assertIn("LICENSE", (licenses / "JHorror_Night_Sounds_FREE_README.txt").read_text(encoding="utf-8"))
        credits = "\n".join(MainMenu.CREDITS)
        self.assertIn("MOMIZizm MUSiC", credits)
        self.assertIn("music.storyinvention.com", credits)
        self.assertIn("yosa lab", credits)

    def test_music_is_defined_for_menu_every_region_and_boss(self):
        self.assertEqual(set(MUSIC_FILES), {"menu", "boss", *REGIONS})

    def test_manager_preloads_every_declared_clip(self):
        self.assertTrue(self.audio.available)
        self.assertEqual(set(self.audio.loaded_sounds), set(SOUND_FILES) | set(AMBIENCE_LOOPS.values()))

    def test_missing_files_are_skipped_without_crashing(self):
        with tempfile.TemporaryDirectory() as empty:
            audio = AudioManager(store=self.store, root=Path(empty))
            self.assertTrue(audio.available)
            self.assertEqual(audio.loaded_sounds, ())
            self.assertFalse(audio.play_sfx("hit_landed"))
            self.assertFalse(audio.play_music("nonsense"))
            audio.play_music("menu")
            self.assertIsNone(audio.music_key)
            audio.set_ambience("realm_between_worlds")
            self.assertIsNone(audio.ambience_key)
            advance(audio, 2.0)
            audio.play_alert("hostile")
            audio.update_footsteps(1.0, True)
            audio.shutdown()


# ----------------------------------------------------------------------- music

class MusicTests(AudioTestCase):
    def test_music_follows_menu_region_and_boss(self):
        game = self.make_game()
        self.assertEqual(self.audio.music_key, "menu")
        game.state_manager.transition_to(GameState.EXPLORATION)
        advance(self.audio, 3.0)
        self.assertEqual(self.audio.music_key, "kagehama_village")
        for region in REGIONS:
            game.campaign.current_region = region
            game._refresh_audio_scene()
            advance(self.audio, 3.0)
            self.assertEqual(self.audio.music_key, region)
        enemy = self.enter_combat(game)
        game._engage_enemy(enemy)
        advance(self.audio, 3.0)
        self.assertEqual(self.audio.music_key, game.campaign.current_region)  # ordinary fights keep region music
        for encounter in ("kagehama_abandoned_prior", "guardian_ashen_oni"):
            with self.subTest(encounter=encounter):
                boss = Enemy.from_spawn(SPAWN_BY_ID[encounter])
                boss.place_at(enemy.rect.centerx, enemy.rect.centery)
                game.combat = RealtimeCombat(game.player, boss)
                game._refresh_audio_scene()
                advance(self.audio, 3.0)
                self.assertEqual(self.audio.music_key, "boss")
                self.assertIsNone(self.audio.ambience_key)
                self.assertIsNone(self.audio._ambience_pending)
        game.combat = None
        game._refresh_audio_scene()
        advance(self.audio, 3.0)
        self.assertEqual(self.audio.music_key, game.campaign.current_region)
        game.state_manager.transition_to(GameState.MENU)
        advance(self.audio, 3.0)
        self.assertEqual(self.audio.music_key, "menu")

    def test_music_crossfades_instead_of_cutting(self):
        self.assertTrue(self.audio.play_music("menu"))
        advance(self.audio, manager_module.AudioManager.MUSIC_FADE + 0.1)
        self.assertTrue(self.audio.play_music("boss"))
        self.assertEqual(self.audio.music_key, "menu")
        self.assertLess(pygame.mixer.music.get_volume(), 1.0)
        advance(self.audio, 2 * manager_module.AudioManager.MUSIC_FADE + 0.1)
        self.assertEqual(self.audio.music_key, "boss")
        self.assertTrue(pygame.mixer.music.get_busy())
        self.assert_volume(pygame.mixer.music.get_volume(), DEFAULT_AUDIO_SETTINGS.music)

    def test_repeated_music_request_is_a_no_op(self):
        self.audio.play_music("menu")
        advance(self.audio, 2.0)
        self.assertFalse(self.audio.play_music("menu"))

    def test_new_track_never_blips_at_full_volume_before_its_fade(self):
        self.assertTrue(self.audio.play_music("menu"))
        self.assertEqual(pygame.mixer.music.get_volume(), 0.0)
        advance(self.audio, 2.0)
        self.audio.play_music("boss")
        for _ in range(80):
            self.audio.update(1 / 60)
            if self.audio.music_key == "boss":
                self.assertLessEqual(pygame.mixer.music.get_volume(), DEFAULT_AUDIO_SETTINGS.music * 0.15)
                break

    def test_music_fades_out_to_silence_when_requested(self):
        self.audio.play_music("menu")
        advance(self.audio, 2.0)
        self.audio.play_music(None)
        advance(self.audio, 2.0)
        self.assertIsNone(self.audio.music_key)
        self.assertFalse(pygame.mixer.music.get_busy())


# -------------------------------------------------------------------- ambience

class AmbienceTests(AudioTestCase):
    def test_ambience_loop_follows_region_and_never_stacks(self):
        game = self.make_game()
        game.state_manager.transition_to(GameState.EXPLORATION)
        self.assertIsNone(self.audio.ambience_key)
        game.campaign.current_region = "realm_between_worlds"
        game._refresh_audio_scene()
        self.assertEqual(self.audio.ambience_key, AMBIENCE_LOOPS["realm_between_worlds"])
        loop_channel = pygame.mixer.Channel(0)
        self.assertTrue(loop_channel.get_busy())
        self.assertFalse(self.audio.set_ambience("realm_between_worlds"))
        game.campaign.current_region = "cedar_forest"
        game._refresh_audio_scene()
        advance(self.audio, 2.0)
        self.assertIsNone(self.audio.ambience_key)
        self.assertFalse(loop_channel.get_busy())
        busy = [index for index in range(pygame.mixer.get_num_channels()) if pygame.mixer.Channel(index).get_busy()]
        self.assertEqual(busy, [])

    def test_ambience_keeps_its_reserved_channel_under_sfx_pressure(self):
        self.audio.set_ambience("realm_between_worlds")
        loop_sound = pygame.mixer.Channel(0).get_sound()
        self.assertIsNotNone(loop_sound)
        for _ in range(40):
            self.audio._last_played.clear()
            self.audio.play_sfx("hit_landed")
        self.assertIs(pygame.mixer.Channel(0).get_sound(), loop_sound)
        self.assertTrue(pygame.mixer.Channel(0).get_busy())

    def test_village_accents_play_on_the_ambience_bus_at_random_intervals(self):
        self.audio.set_ambience("kagehama_village")
        self.assertIsNone(self.audio.ambience_key)
        played = []
        real = self.audio.play_sfx
        self.audio.play_sfx = lambda key: (played.append(key), real(key))[1]
        gaps = []
        previous = 0.0
        for _ in range(240 * 60):
            self.audio.update(1 / 60)
            if len(played) > len(gaps):
                gaps.append(self.audio._clock - previous)
                previous = self.audio._clock
        self.assertGreaterEqual(len(played), 2)
        low, high = AMBIENCE_ACCENTS["kagehama_village"][1:]
        self.assertTrue(all(low - 0.05 <= gap <= high + 0.05 for gap in gaps), gaps)
        channel = next(index for index in range(1, pygame.mixer.get_num_channels())
                       if pygame.mixer.Channel(index).get_busy() and pygame.mixer.Channel(index).get_sound() is self.audio._sounds["village_shishi_odoshi"])
        self.assert_volume(pygame.mixer.Channel(channel).get_volume(),
                           manager_module.SOUND_GAIN["village_shishi_odoshi"] * DEFAULT_AUDIO_SETTINGS.ambience)


# ------------------------------------------------------------------------ sfx

class SoundEffectTests(AudioTestCase):
    def sfx_channel_for(self, key):
        sound = self.audio._sounds[key]
        for index in range(1, pygame.mixer.get_num_channels()):
            channel = pygame.mixer.Channel(index)
            if channel.get_busy() and channel.get_sound() is sound:
                return channel
        return None

    def test_repeats_inside_the_cooldown_are_dropped(self):
        self.assertTrue(self.audio.play_sfx("hit_landed"))
        self.assertFalse(self.audio.play_sfx("hit_landed"))
        with patch.object(AudioManager, "_sfx_now", return_value=AudioManager._sfx_now() + 1.0):
            self.assertTrue(self.audio.play_sfx("hit_landed"))

    def test_unknown_or_unloaded_effects_are_ignored(self):
        self.assertFalse(self.audio.play_sfx("explosion"))

    def test_combat_events_map_to_real_clips(self):
        spies = []
        self.audio.play_sfx = lambda key: spies.append(key) or True
        for event in ("enemy_attack", "player_hit", "player_hurt", "counter", "mask_ability", "boss_phase"):
            self.audio.play_combat_event(event)
        self.assertEqual(spies, ["attack_light", "hit_landed", "alert_rustle", "attack_heavy", "mask_equip", "attack_heavy"])

    def test_combat_logic_raises_sound_events_on_hits(self):
        player = Player(100, 100)
        enemy = Enemy(150, 100)
        combat = RealtimeCombat(player, enemy)
        combat.target_assist.enabled = False
        self.assertTrue(combat.start_light((300, 136)))
        events = []
        for _ in range(10):
            combat.update(1 / 60)
            events.extend(combat.drain_events())
        self.assertIn("player_hit", events)
        self.assertEqual(combat.drain_events(), [])

    def test_game_update_forwards_combat_events_to_audio(self):
        game = self.make_game()
        game.state_manager.transition_to(GameState.EXPLORATION)
        enemy = self.enter_combat(game)
        game.combat.start_light((enemy.rect.centerx, enemy.rect.centery))
        self.audio.play_combat_event = Mock()
        for _ in range(8):
            game._update(1 / 60)
        self.audio.play_combat_event.assert_any_call("player_hit")

    def test_mask_switch_uses_the_mask_sound_not_a_generic_ui_click(self):
        game = self.make_game()
        game.state_manager.transition_to(GameState.EXPLORATION)
        self.enter_combat(game)
        game._refresh_audio_scene()
        game.player.mask_manager.owned.update({MaskType.WRATH, MaskType.GRIEF})
        played = []
        self.audio.play_sfx = lambda key: played.append(key) or True
        game._cycle_mask(1)
        self.assertIn("mask_equip", played)
        self.assertNotIn("ui_open", played)

    def test_footsteps_alternate_and_stop_when_idle(self):
        played = []
        self.audio.play_sfx = lambda key: played.append(key) or True
        for _ in range(30):
            self.audio.update_footsteps(1 / 60, True)
        self.assertEqual(played, ["footstep_a"])
        for _ in range(30):
            self.audio.update_footsteps(1 / 60, False)
        self.assertEqual(played, ["footstep_a"])
        with patch.object(AudioManager, "_sfx_now", return_value=99.0):
            for _ in range(30):
                self.audio.update_footsteps(1 / 60, True)
        self.assertEqual(played, ["footstep_a", "footstep_b"])


# ------------------------------------------------------- volumes and settings

class VolumeAndSettingsTests(AudioTestCase):
    def test_buses_are_independent(self):
        self.audio.apply_settings(AudioSettings(0.0, 0.0, 0.5, False))
        self.audio.play_music("menu")
        self.audio.set_ambience("realm_between_worlds")
        advance(self.audio, 2.0)
        self.audio.play_sfx("hit_landed")
        self.assertEqual(pygame.mixer.music.get_volume(), 0.0)
        self.assertEqual(pygame.mixer.Channel(0).get_volume(), 0.0)
        channel = next(pygame.mixer.Channel(i) for i in range(1, 16)
                       if pygame.mixer.Channel(i).get_busy() and pygame.mixer.Channel(i).get_sound() is self.audio._sounds["hit_landed"])
        self.assert_volume(channel.get_volume(), manager_module.SOUND_GAIN["hit_landed"] * 0.5)

        self.audio.apply_settings(AudioSettings(1.0, 0.5, 0.0, False))
        self.assert_volume(pygame.mixer.music.get_volume(), 1.0)
        self.assert_volume(pygame.mixer.Channel(0).get_volume(),
                           manager_module.AudioManager.AMBIENCE_LOOP_GAIN * 0.5)
        self.assertEqual(channel.get_volume(), 0.0)

    def test_mute_silences_every_bus_and_unmute_restores_it(self):
        self.audio.play_music("menu")
        self.audio.set_ambience("realm_between_worlds")
        advance(self.audio, 2.0)
        self.audio.play_sfx("ui_open")
        before = pygame.mixer.music.get_volume()
        self.audio.apply_settings(AudioSettings(0.6, 0.45, 0.7, True))
        self.assertEqual(pygame.mixer.music.get_volume(), 0.0)
        self.assertEqual(pygame.mixer.Channel(0).get_volume(), 0.0)
        self.assertTrue(all(pygame.mixer.Channel(i).get_volume() == 0.0
                            for i in range(1, pygame.mixer.get_num_channels()) if pygame.mixer.Channel(i).get_busy()))
        self.assertFalse(self.audio.play_sfx("ui_close"))
        self.audio.apply_settings(AudioSettings(0.6, 0.45, 0.7, False))
        self.assert_volume(pygame.mixer.music.get_volume(), before)
        self.assertGreater(pygame.mixer.Channel(0).get_volume(), 0.0)
        self.assertTrue(self.audio.play_sfx("ui_close"))

    def test_settings_persist_and_reload(self):
        self.audio.apply_settings(AudioSettings(0.2, 0.3, 0.4, True))
        reloaded = AudioSettingsStore(self.store.path).load()
        self.assertEqual(reloaded, AudioSettings(0.2, 0.3, 0.4, True))
        self.assertEqual(AudioManager(store=self.store).settings, AudioSettings(0.2, 0.3, 0.4, True))

    def test_missing_or_corrupt_settings_fall_back_to_defaults(self):
        self.assertEqual(self.store.load(), DEFAULT_AUDIO_SETTINGS)
        self.store.path.write_text("{not json", encoding="utf-8")
        self.assertEqual(self.store.load(), DEFAULT_AUDIO_SETTINGS)
        self.store.path.write_text(json.dumps({"version": 99, "settings": {"music": 1}}), encoding="utf-8")
        self.assertEqual(self.store.load(), DEFAULT_AUDIO_SETTINGS)
        self.assertEqual(AudioSettings.from_dict({"music": 7, "ambience": -3, "sfx": "loud", "muted": 1}),
                         AudioSettings(1.0, 0.0, DEFAULT_AUDIO_SETTINGS.sfx, True))

    def test_replaced_changes_only_the_named_fields(self):
        base = AudioSettings(music=0.2, ambience=0.3, sfx=0.4, muted=False)
        self.assertEqual(base.replaced(), base)
        self.assertEqual(base.replaced(sfx=0.9), AudioSettings(0.2, 0.3, 0.9, False))
        self.assertEqual(base.replaced(muted=True), AudioSettings(0.2, 0.3, 0.4, True))
        self.assertEqual(base.replaced(music=2.0), AudioSettings(1.0, 0.3, 0.4, False))

    def test_restore_defaults(self):
        self.audio.apply_settings(AudioSettings(0.1, 0.1, 0.1, True))
        self.assertEqual(self.audio.reset_settings(), DEFAULT_AUDIO_SETTINGS)
        self.assertEqual(self.store.load(), DEFAULT_AUDIO_SETTINGS)

    def test_shutdown_stops_music_and_every_channel(self):
        self.audio.play_music("menu")
        self.audio.set_ambience("realm_between_worlds")
        advance(self.audio, 1.0)
        self.audio.play_sfx("ui_open")
        self.audio.shutdown()
        self.assertFalse(pygame.mixer.music.get_busy())
        self.assertFalse(any(pygame.mixer.Channel(i).get_busy() for i in range(pygame.mixer.get_num_channels())))
        self.assertIsNone(self.audio.music_key)
        self.assertIsNone(self.audio.ambience_key)


# ---------------------------------------------------------------- settings ui

class SettingsMenuTests(AudioTestCase):
    def test_slider_geometry_and_values(self):
        menu = MainMenu()
        track = menu.settings_slider_rect("music")
        self.assertEqual(menu.settings_slider_at(track.center), "music")
        self.assertEqual(menu.settings_slider_at((10, 10)), None)
        self.assertEqual(menu.settings_slider_value("music", (track.left, track.centery)), 0.0)
        self.assertEqual(menu.settings_slider_value("music", (track.right, track.centery)), 1.0)
        self.assertEqual(menu.settings_slider_value("music", (track.centerx + 5000, track.centery)), 1.0)
        self.assertAlmostEqual(menu.settings_slider_value("sfx", (menu.settings_slider_rect("sfx").centerx, 0)), 0.5, places=2)
        for rect in (menu._mute_rect, menu._restore_rect, menu._toggle_rect, menu.settings_back_button):
            self.assertTrue(menu._SETTINGS_PANEL.contains(rect), rect)
        self.assertFalse(menu.settings_back_button.colliderect(menu._restore_rect))

    def test_click_drag_and_keyboard_change_and_save_levels(self):
        game = self.make_game()
        game.menu.draw_settings_panel(game.screen, False, game.audio.settings)
        game.state_manager.transition_to(GameState.EXPLORATION)
        game.state_manager.transition_to(GameState.MENU)
        game.state_manager.transition_to(GameState.SETTINGS)
        track = game.menu.settings_slider_rect("music")

        def send(event_type, pos, **attrs):
            game._handle_events()  # drain
            pygame.event.post(pygame.event.Event(event_type, pos=pos, **attrs))
            game._handle_events()

        send(pygame.MOUSEBUTTONDOWN, (track.left + track.width // 4, track.centery), button=1)
        self.assertEqual(game.audio.settings.music, 0.25)
        self.assertEqual(game._dragging_slider, "music")
        send(pygame.MOUSEMOTION, (track.left + track.width * 3 // 4, track.centery), buttons=(1, 0, 0), rel=(10, 0))
        self.assertEqual(game.audio.settings.music, 0.75)
        send(pygame.MOUSEBUTTONUP, (track.right, track.centery), button=1)
        self.assertIsNone(game._dragging_slider)
        send(pygame.MOUSEMOTION, (track.left, track.centery), buttons=(0, 0, 0), rel=(-10, 0))
        self.assertEqual(game.audio.settings.music, 0.75)
        self.assertEqual(self.store.load().music, 0.75)
        self.assertEqual(game.audio.settings.sfx, DEFAULT_AUDIO_SETTINGS.sfx)

        for key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_RIGHT):
            game._handle_events()
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
            game._handle_events()
        self.assertEqual(game.audio.settings.ambience, round(DEFAULT_AUDIO_SETTINGS.ambience + 0.2, 2))

        mute = game.menu._mute_rect
        send(pygame.MOUSEBUTTONDOWN, mute.center, button=1)
        self.assertTrue(game.audio.settings.muted)
        send(pygame.MOUSEBUTTONDOWN, game.menu._restore_rect.center, button=1)
        self.assertEqual(game.audio.settings, DEFAULT_AUDIO_SETTINGS)
        send(pygame.MOUSEBUTTONDOWN, game.menu.settings_back_button.center, button=1)
        self.assertEqual(game.state_manager.current_state, GameState.MENU)

    def test_each_audio_row_keeps_the_other_channels(self):
        """Lowering one slider must not snap the untouched channels back to defaults."""
        game = self.make_game()
        game.state_manager.transition_to(GameState.SETTINGS)
        game.audio.apply_settings(AudioSettings(music=0.24, ambience=0.4, sfx=0.1, muted=False))

        track = game.menu.settings_slider_rect("sfx")
        game._dragging_slider = "sfx"
        game._set_audio_level("sfx", (track.centerx, track.centery))
        self.assertEqual(game.audio.settings, AudioSettings(0.24, 0.4, 0.5, False))

        game.menu.settings_selection = game.menu.SETTINGS_ROWS.index("music")
        game._step_audio_setting("music", 1)
        self.assertEqual(game.audio.settings, AudioSettings(0.34, 0.4, 0.5, False))

        game._step_audio_setting("muted", 1)
        self.assertEqual(game.audio.settings, AudioSettings(0.34, 0.4, 0.5, True))
        self.assertEqual(self.store.load(), game.audio.settings)

        game._step_audio_setting("restore", 1)
        self.assertEqual(game.audio.settings, DEFAULT_AUDIO_SETTINGS)

    def test_settings_panel_renders_for_extreme_values(self):
        menu = MainMenu()
        for selection, settings in enumerate((AudioSettings(0, 0, 0, True), AudioSettings(1, 1, 1, False))):
            menu.settings_selection = selection
            menu.draw_settings_panel(game_screen := pygame.Surface((1280, 720)), True, settings)
            self.assertTrue(game_screen.get_bounding_rect().width > 0)


if __name__ == "__main__":
    unittest.main()
