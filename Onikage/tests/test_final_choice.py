import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.art.fonts.ui import create_ui_fonts
from onikage.campaign import CampaignProgress, LORE_FRAGMENTS, REGION_ORDER
from onikage.game import ENDING_OPTIONS, Game
from onikage.game_state import GameManager, GameState
from onikage.masks import MaskType
from onikage.player import Player
from onikage.quests import QuestLog
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.save_data import SaveData, SaveManager


class FinalChoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        if pygame.display.get_surface() is None:
            pygame.display.set_mode(Game.SCREEN_SIZE)

    def make_game(self, final_defeated=True, ending=None):
        game = Game.__new__(Game)
        game.player = Player(1166, 592)
        game.player.direction = "up"
        game.world = RealmBetweenWorlds()
        game.world.wraith.health = 0 if final_defeated else 420
        game.campaign = CampaignProgress(
            current_region="realm_between_worlds",
            unlocked_regions=list(REGION_ORDER),
            defeated_guardians=["nameless_one"] if final_defeated else [],
            ending=ending,
        )
        game.combat = None
        game.state_manager = GameManager()
        game.state_manager.transition_to(GameState.EXPLORATION)
        game.audio = Mock()
        game.menu = Mock()
        game.dialogue = Mock()
        game.quest_log = QuestLog()
        game.camera = pygame.Vector2()
        game.notice = ""
        game.notice_time = 0.0
        game.visual_time = 1.25
        game.final_choice_index = 0
        game.final_choice_save_succeeded = None
        game._autosave_elapsed = 0.0
        game._save_progress = Mock(return_value=True)
        game.screen = pygame.Surface(Game.SCREEN_SIZE)
        game.overlay_surface = pygame.Surface(Game.SCREEN_SIZE, pygame.SRCALPHA)
        game.title_font, game.body_font, game.small_font = create_ui_fonts()
        return game

    def dispatch(self, game, event):
        with patch("pygame.event.get", return_value=[event]):
            game._handle_events()

    def key(self, key):
        return pygame.event.Event(pygame.KEYDOWN, {"key": key})

    def test_final_choice_has_explicit_valid_transitions(self):
        manager = GameManager()
        manager.transition_to(GameState.FINAL_CHOICE)
        manager.transition_to(GameState.EXPLORATION)
        manager.transition_to(GameState.FINAL_CHOICE)
        manager.transition_to(GameState.MENU)
        with self.assertRaises(ValueError):
            manager.transition_to(GameState.INVENTORY)

    def test_ending_descriptors_cover_all_campaign_choices(self):
        self.assertEqual(
            tuple(option.ending for option in ENDING_OPTIONS),
            ("humanity", "curse", "exile"),
        )
        for option in ENDING_OPTIONS:
            self.assertTrue(option.title)
            self.assertTrue(option.summary)
            self.assertTrue(LORE_FRAGMENTS[f"{option.ending}_ending"]["text"])

    def test_choice_cannot_open_before_final_victory(self):
        game = self.make_game(final_defeated=False)
        self.assertFalse(game._open_final_choice())
        self.assertEqual(game.state_manager.current_state, GameState.EXPLORATION)
        game.audio.play_ui.assert_not_called()

    def test_choice_opens_after_final_victory_and_resets_selection(self):
        game = self.make_game()
        game.final_choice_index = 2
        self.assertTrue(game._open_final_choice())
        self.assertEqual(game.state_manager.current_state, GameState.FINAL_CHOICE)
        self.assertEqual(game.final_choice_index, 0)
        game.audio.play_ui.assert_called_once_with(opening=True)

    def test_choice_does_not_reopen_after_an_ending_is_chosen(self):
        game = self.make_game(ending="exile")
        self.assertFalse(game._open_final_choice())
        self.assertEqual(game.state_manager.current_state, GameState.EXPLORATION)

    def test_final_guardian_victory_hands_off_to_choice_screen(self):
        game = self.make_game(final_defeated=False)
        enemy = SimpleNamespace(
            name="Nameless One",
            experience_reward=400,
            rect=pygame.Rect(1164, 588, 40, 50),
            set_animation=Mock(),
        )
        game.world.obstacles.append(enemy.rect)
        game.combat = SimpleNamespace(
            finished=True,
            result="victory",
            experience_awarded=False,
            enemy=enemy,
        )

        game._resolve_combat()

        self.assertIsNone(game.combat)
        self.assertEqual(game.state_manager.current_state, GameState.FINAL_CHOICE)
        self.assertIn("nameless_one", game.campaign.defeated_guardians)
        self.assertIn(MaskType.DECEPTION, game.player.mask_manager.owned)
        self.assertNotIn(enemy.rect, game.world.obstacles)
        game._save_progress.assert_called_once_with()

    def test_non_final_guardian_victory_keeps_exploration_open(self):
        game = self.make_game(final_defeated=False)
        enemy = SimpleNamespace(
            name="Ashen Oni",
            experience_reward=100,
            rect=pygame.Rect(500, 500, 40, 50),
            set_animation=Mock(),
        )
        game.combat = SimpleNamespace(
            finished=True,
            result="victory",
            experience_awarded=False,
            enemy=enemy,
        )

        game._resolve_combat()

        self.assertEqual(game.state_manager.current_state, GameState.EXPLORATION)
        self.assertIn("ashen_oni", game.campaign.defeated_guardians)
        self.assertNotIn("nameless_one", game.campaign.defeated_guardians)

    def test_old_ending_hotkeys_no_long_choose_an_ending(self):
        game = self.make_game()
        game._start_battle = Mock()

        self.dispatch(game, self.key(pygame.K_h))
        self.dispatch(game, self.key(pygame.K_c))
        self.dispatch(game, self.key(pygame.K_x))

        self.assertIsNone(game.campaign.ending)
        self.assertEqual(game.state_manager.current_state, GameState.EXPLORATION)
        game._start_battle.assert_called_once_with()
        game._save_progress.assert_not_called()

    def test_combat_key_is_ignored_on_choice_screen(self):
        game = self.make_game()
        game._open_final_choice()
        game._start_battle = Mock()

        self.dispatch(game, self.key(pygame.K_c))

        self.assertIsNone(game.campaign.ending)
        self.assertEqual(game.state_manager.current_state, GameState.FINAL_CHOICE)
        game._start_battle.assert_not_called()

    def test_keyboard_selection_wraps_in_both_directions(self):
        game = self.make_game()
        game._open_final_choice()

        self.dispatch(game, self.key(pygame.K_LEFT))
        self.assertEqual(game.final_choice_index, 2)
        self.dispatch(game, self.key(pygame.K_d))
        self.assertEqual(game.final_choice_index, 0)
        self.dispatch(game, self.key(pygame.K_a))
        self.assertEqual(game.final_choice_index, 2)
        self.dispatch(game, self.key(pygame.K_RIGHT))
        self.assertEqual(game.final_choice_index, 0)

    def test_number_keys_select_without_confirming(self):
        game = self.make_game()
        game._open_final_choice()

        self.dispatch(game, self.key(pygame.K_2))

        self.assertEqual(game.final_choice_index, 1)
        self.assertIsNone(game.campaign.ending)
        game._save_progress.assert_not_called()

    def test_enter_confirms_the_selected_ending(self):
        for index, option in enumerate(ENDING_OPTIONS):
            with self.subTest(ending=option.ending):
                game = self.make_game()
                game._open_final_choice()
                game.final_choice_index = index

                self.dispatch(game, self.key(pygame.K_RETURN))

                self.assertEqual(game.campaign.ending, option.ending)
                self.assertIn(f"{option.ending}_ending", game.campaign.lore_unlocked)
                self.assertEqual(game.state_manager.current_state, GameState.FINAL_CHOICE)
                self.assertTrue(game.final_choice_save_succeeded)
                game._save_progress.assert_called_once_with()

    def test_e_and_space_also_confirm_the_selected_ending(self):
        for key in (pygame.K_e, pygame.K_SPACE):
            with self.subTest(key=key):
                game = self.make_game()
                game._open_final_choice()
                game.final_choice_index = 2
                self.dispatch(game, self.key(key))
                self.assertEqual(game.campaign.ending, "exile")

    def test_escape_before_selection_returns_to_exploration(self):
        game = self.make_game()
        game._open_final_choice()

        self.dispatch(game, self.key(pygame.K_ESCAPE))

        self.assertEqual(game.state_manager.current_state, GameState.EXPLORATION)
        self.assertIsNone(game.campaign.ending)
        self.assertIn("altar", game.notice)
        game._save_progress.assert_not_called()

    def test_mouse_hover_and_card_click_select_then_button_confirms(self):
        game = self.make_game()
        game._open_final_choice()
        third_card = Game.FINAL_CHOICE_CARDS[2]

        self.dispatch(
            game,
            pygame.event.Event(pygame.MOUSEMOTION, {"pos": third_card.center}),
        )
        self.assertEqual(game.final_choice_index, 2)
        self.assertIsNone(game.campaign.ending)
        self.dispatch(
            game,
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": third_card.center}),
        )
        self.assertIsNone(game.campaign.ending)
        self.dispatch(
            game,
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": Game.FINAL_CHOICE_CONFIRM.center},
            ),
        )

        self.assertEqual(game.campaign.ending, "exile")
        game._save_progress.assert_called_once_with()

    def test_result_screen_returns_to_menu_by_keyboard_or_mouse(self):
        for event in (
            self.key(pygame.K_ESCAPE),
            self.key(pygame.K_RETURN),
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": Game.FINAL_CHOICE_RETURN.center},
            ),
        ):
            with self.subTest(event=event.type):
                game = self.make_game()
                game._open_final_choice()
                game._confirm_final_choice()
                self.dispatch(game, event)
                self.assertEqual(game.state_manager.current_state, GameState.MENU)
                game.menu.set_resume_available.assert_called_once_with(True)

    def test_final_choice_can_be_reopened_at_the_altar(self):
        game = self.make_game()
        game.world.obstacles = [
            obstacle for obstacle in game.world.obstacles
            if obstacle is not game.world.wraith.rect
        ]

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual((target.kind, target.key, target.label), ("final_choice", "E", "CHOOSE"))
        self.dispatch(game, self.key(pygame.K_e))
        self.assertEqual(game.state_manager.current_state, GameState.FINAL_CHOICE)

    def test_altar_does_not_offer_choice_before_victory_or_after_ending(self):
        for final_defeated, ending in ((False, None), (True, "humanity")):
            with self.subTest(final_defeated=final_defeated, ending=ending):
                game = self.make_game(final_defeated=final_defeated, ending=ending)
                target = game._resolve_interaction_target()
                self.assertTrue(target is None or target.kind != "final_choice")

    def test_continue_recovers_a_post_victory_save_without_an_ending(self):
        with tempfile.TemporaryDirectory() as directory:
            save = SaveData(
                player_x=1166,
                player_y=592,
                direction="up",
                wraith_health=0,
                campaign=CampaignProgress(
                    current_region="realm_between_worlds",
                    unlocked_regions=list(REGION_ORDER),
                    defeated_guardians=["nameless_one"],
                ).to_dict(),
            )
            save_manager = SaveManager(Path(directory) / "save.json")
            save_manager.save(save)
            game = self.make_game()
            game.save_manager = save_manager
            game.state_manager.transition_to(GameState.MENU)

            game._continue_game()

            self.assertEqual(game.state_manager.current_state, GameState.FINAL_CHOICE)
            self.assertIsNone(game.campaign.ending)
            self.assertIn("deception", game.campaign.lore_unlocked)
            game._save_progress.assert_called_once_with()

    def test_continue_with_a_chosen_ending_returns_to_exploration(self):
        with tempfile.TemporaryDirectory() as directory:
            campaign = CampaignProgress(
                current_region="realm_between_worlds",
                unlocked_regions=list(REGION_ORDER),
                defeated_guardians=["nameless_one"],
            )
            campaign.choose_ending("curse")
            save_manager = SaveManager(Path(directory) / "save.json")
            save_manager.save(
                SaveData(
                    player_x=1166,
                    player_y=592,
                    direction="up",
                    wraith_health=0,
                    campaign=campaign.to_dict(),
                )
            )
            game = self.make_game()
            game.save_manager = save_manager
            game.state_manager.transition_to(GameState.MENU)

            game._continue_game()

            self.assertEqual(game.state_manager.current_state, GameState.EXPLORATION)
            self.assertEqual(game.campaign.ending, "curse")
            self.assertIn("curse_ending", game.campaign.lore_unlocked)

    def test_every_confirmed_ending_survives_a_real_save_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            for index, option in enumerate(ENDING_OPTIONS):
                with self.subTest(ending=option.ending):
                    game = self.make_game()
                    game.save_manager = SaveManager(Path(directory) / f"{option.ending}.json")
                    del game._save_progress
                    game._open_final_choice()
                    game.final_choice_index = index

                    game._confirm_final_choice()

                    loaded = game.save_manager.load()
                    self.assertIsNotNone(loaded)
                    self.assertEqual(loaded.campaign["ending"], option.ending)
                    self.assertIn(f"{option.ending}_ending", loaded.campaign["lore_unlocked"])
                    self.assertTrue(game.final_choice_save_succeeded)

    def test_save_failure_is_reported_on_the_result_screen(self):
        game = self.make_game()
        game._open_final_choice()
        game._save_progress = Mock(return_value=False)

        game._confirm_final_choice()
        game._draw_ending_result()

        self.assertEqual(game.campaign.ending, "humanity")
        self.assertFalse(game.final_choice_save_succeeded)
        self.assertEqual(game.state_manager.current_state, GameState.FINAL_CHOICE)

    def test_wrapped_text_does_not_draw_gameplay_hud(self):
        game = self.make_game()
        game.small_font = Mock(wraps=game.small_font)

        game._draw_wrapped_text(
            "A wrapped line used by an interface panel.",
            game.body_font,
            (20, 20),
            300,
            (255, 255, 255),
        )

        rendered_text = [call.args[0] for call in game.small_font.render.call_args_list]
        self.assertNotIn("J JOURNAL", rendered_text)

    def test_gameplay_hud_still_shows_journal_hint_without_an_active_quest(self):
        game = self.make_game()
        game.small_font = Mock(wraps=game.small_font)

        game._draw_hud()

        rendered_text = [call.args[0] for call in game.small_font.render.call_args_list]
        self.assertTrue(any("J JOURNAL" in text for text in rendered_text))

    def test_choice_screen_draws_each_selected_card(self):
        for index, option in enumerate(ENDING_OPTIONS):
            with self.subTest(ending=option.ending):
                game = self.make_game()
                game._open_final_choice()
                game.final_choice_index = index

                game._draw()

                card = Game.FINAL_CHOICE_CARDS[index]
                self.assertEqual(game.screen.get_at((card.left, card.centery)), (*option.accent, 255))

    def test_result_screen_draws_every_ending(self):
        for option in ENDING_OPTIONS:
            with self.subTest(ending=option.ending):
                game = self.make_game()
                game._open_final_choice()
                game.final_choice_index = next(
                    index for index, entry in enumerate(ENDING_OPTIONS)
                    if entry.ending == option.ending
                )
                game._confirm_final_choice()

                game._draw()

                self.assertEqual(
                    game.screen.get_at((Game.FINAL_CHOICE_RETURN.left, Game.FINAL_CHOICE_RETURN.centery)),
                    (*option.accent, 255),
                )


if __name__ == "__main__":
    unittest.main()
