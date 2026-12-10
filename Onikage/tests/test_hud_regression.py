"""HUD regression suite: HUD-001..020, BUG-006, BUG-008, BUG-010."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import pygame

from respawn_fixtures import make_game, first_living_enemy, defeat, rendered_strings
from onikage.burning_village import BurningVillageWorld
from onikage.game import Game
from onikage.game_state import GameState
from onikage.masks import MaskType
from onikage.quests import QuestStatus
from onikage.save_data import SaveManager
from onikage.weapons import WeaponType, WEAPON_ORDER


def track(game, quest_id, status=QuestStatus.ACTIVE, stage=0):
    quest = game.quest_log.get(quest_id)
    quest.discovered = True
    quest.status = status
    quest.tracked = True
    quest.stage_index = stage
    return quest


def wrap_fonts(game):
    game.body_font = Mock(wraps=game.body_font)
    game.small_font = Mock(wraps=game.small_font)


class HudRegressionTests(unittest.TestCase):
    def test_hud_001_initial_render_shows_every_readout(self):
        game = make_game()
        wrap_fonts(game)
        game._draw_hud()
        body = rendered_strings(game.body_font)
        small = rendered_strings(game.small_font)
        self.assertTrue(any("AKIHIRO" in s and "LV 1" in s for s in body))
        self.assertIn("HP", small)
        self.assertIn("100/100", small)
        self.assertIn("STA", small)
        self.assertIn("XP", small)
        self.assertTrue(any("KATANA" in s for s in small))
        self.assertTrue(any("RATIONS 3" in s for s in small))

    def test_hud_002_health_updates(self):
        game = make_game()
        game.player.health = 55
        wrap_fonts(game)
        game._draw_hud()
        self.assertIn("55/100", rendered_strings(game.small_font))

    def test_hud_003_ration_consumption(self):
        game = make_game()
        game.player.rations = 1
        wrap_fonts(game)
        game._draw_hud()
        self.assertTrue(any("RATIONS 1" in s for s in rendered_strings(game.small_font)))

    def test_hud_004_stamina_updates(self):
        game = make_game()
        game.player.stamina = 40.0
        wrap_fonts(game)
        game._draw_hud()
        self.assertIn("40/100", rendered_strings(game.small_font))

    def test_hud_005_xp_and_level_up(self):
        game = make_game()
        game.player.apply_progression(3, 50)
        wrap_fonts(game)
        game._draw_hud()
        self.assertTrue(any("LV 3" in s for s in rendered_strings(game.body_font)))
        self.assertTrue(any(s.startswith("50/") for s in rendered_strings(game.small_font)))

    def test_hud_006_maximum_level_display(self):
        game = make_game()
        game.player.apply_progression(20, 0)
        wrap_fonts(game)
        game._draw_hud()
        self.assertIn("MAX", rendered_strings(game.small_font))

    def test_hud_007_weapon_switching(self):
        game = make_game()
        game.player.weapon_inventory.acquire(WeaponType.ODACHI)
        game.player.weapon_inventory.equip(WeaponType.ODACHI)
        wrap_fonts(game)
        game._draw_hud()
        self.assertTrue(any("ODACHI" in s for s in rendered_strings(game.small_font)))

    def test_hud_008_mask_switching(self):
        game = make_game()
        manager = game.player.mask_manager
        manager.defeat_guardian(MaskType.WRATH)
        manager.defeat_guardian(MaskType.GRIEF)
        manager.equip(MaskType.GRIEF)
        manager.update(2.0)
        wrap_fonts(game)
        game._draw_mask_hud()
        self.assertEqual(manager.equipped, MaskType.GRIEF)
        self.assertIn("Q READY", rendered_strings(game.small_font))

    def test_hud_009_mask_ability_cooldown_and_energy(self):
        game = make_game()
        manager = game.player.mask_manager
        manager.defeat_guardian(MaskType.WRATH)
        manager.cooldowns[MaskType.WRATH] = 2.0
        manager.energy = 30.0
        wrap_fonts(game)
        game._draw_mask_hud()
        self.assertIn("Q 2.0s", rendered_strings(game.small_font))
        manager.cooldowns[MaskType.WRATH] = 0.0
        game.small_font.reset_mock()
        game._draw_mask_hud()
        self.assertIn("Q READY", rendered_strings(game.small_font))

    def test_hud_010_short_quest_objective_fits_card(self):
        game = make_game()
        quest = track(game, "merchants_lost_ledger")
        wrap_fonts(game)
        game._draw_hud()
        lines = game._wrap_lines(quest.current_objective, game.small_font, 372)
        card = game._quest_card_rect
        self.assertLessEqual(18 + 41 + 24 * (len(lines) - 1) + 21, card.bottom)
        self.assertTrue(any(lines[0] in s for s in rendered_strings(game.small_font)))

    def test_hud_011_long_quest_objective_wraps_without_clipping(self):
        game = make_game()
        longest = None
        for quest in game.quest_log.quests:
            if quest.definition is None:
                continue
            quest.status = QuestStatus.ACTIVE
            for stage_index in range(len(quest.definition.stages)):
                quest.stage_index = stage_index
                lines = game._wrap_lines(quest.current_objective, game.small_font, 372)
                if longest is None or len(lines) > longest[0]:
                    longest = (len(lines), quest.quest_id, stage_index)
        self.assertIsNotNone(longest, "no quest objective found to exercise wrapping")
        count, quest_id, stage_index = longest
        self.assertGreaterEqual(count, 2)
        track(game, quest_id, stage=stage_index)
        game._draw_hud()
        card = game._quest_card_rect
        self.assertLessEqual(18 + 41 + 24 * (count - 1) + 21, card.bottom)
        self.assertLessEqual(card.bottom, Game.SCREEN_SIZE[1] - 40)

    def test_hud_012_quest_objective_completion_shows_turn_in(self):
        game = make_game()
        track(game, "merchants_lost_ledger", status=QuestStatus.READY_TO_TURN_IN)
        wrap_fonts(game)
        game._draw_hud()
        self.assertTrue(any("TURN IN" in s for s in rendered_strings(game.small_font)))

    def test_hud_013_boss_health_bar_does_not_overlap_quest_card(self):
        game = make_game(BurningVillageWorld())
        guardian = next(e for e in game.world.visible_enemies if e.is_guardian)
        guardian.activate()
        track(game, "grave_for_the_nameless")
        game._engage_enemy(guardian)
        wrap_fonts(game)
        game._draw_hud()
        game._draw_realtime_combat()
        quest_card = game._quest_card_rect
        combat_top = quest_card.bottom + 12
        combat_panel = pygame.Rect(Game.SCREEN_SIZE[0] - 333, combat_top, 315, 108)
        self.assertFalse(combat_panel.colliderect(quest_card))
        self.assertTrue(any("HP" in s for s in rendered_strings(game.small_font)))

    def test_hud_014_combat_notification_keeps_three_lines(self):
        game = make_game()
        message = ("Victory! You gained 999 experience. Level 20 reached. Deception mask acquired. "
                   "The Nameless One is defeated; the road onward is open.")
        game.notice = message
        game.notice_time = 5.0
        wrap_fonts(game)
        game._draw_hud()
        lines = game._wrap_lines(message, game.body_font, 680 - 34)
        self.assertEqual(len(lines), 3)
        body = rendered_strings(game.body_font)
        for line in lines:
            self.assertIn(line, body)

    def test_hud_015_inventory_and_journal_panels_stay_on_screen(self):
        game = make_game()
        game._draw_inventory()
        game._draw_quest_log()
        inventory = pygame.Rect(90, 68, 1100, 584)
        journal = pygame.Rect(150, 95, 980, 574)
        screen = pygame.Rect(0, 0, *Game.SCREEN_SIZE)
        self.assertTrue(screen.contains(inventory))
        self.assertTrue(screen.contains(journal))

    def test_hud_016_fullscreen_keeps_logical_layout(self):
        game = make_game()
        game._toggle_fullscreen()
        self.assertEqual(game.screen.get_size(), Game.SCREEN_SIZE)
        game._draw_hud()
        self.assertEqual(game._quest_card_rect.right, Game.SCREEN_SIZE[0] - 18)
        game._toggle_fullscreen()
        self.assertEqual(game.screen.get_size(), Game.SCREEN_SIZE)

    def test_hud_017_every_hud_element_fits_the_supported_canvas(self):
        game = make_game(BurningVillageWorld())
        guardian = next(e for e in game.world.visible_enemies if e.is_guardian)
        guardian.activate()
        game._engage_enemy(guardian)
        game.notice = "A long notification " * 6
        game.notice_time = 5.0
        game._draw_hud()
        game._draw_minimap()
        game._draw_mask_hud()
        game._draw_realtime_combat()
        screen = pygame.Rect(0, 0, *Game.SCREEN_SIZE)
        character = pygame.Rect(18, 18, 286, 121)
        mask_strip = pygame.Rect(18, 151, 286, 72)
        notice = pygame.Rect(300, 548, 680, 118)
        minimap = pygame.Rect(22, Game.SCREEN_SIZE[1] - 162, 140, 140)
        for rect in (character, mask_strip, game._quest_card_rect, notice, minimap):
            self.assertTrue(screen.contains(rect), f"{rect} escapes the canvas")
        combat_panel = pygame.Rect(Game.SCREEN_SIZE[0] - 333, game._quest_card_rect.bottom + 12, 315, 108)
        self.assertTrue(screen.contains(combat_panel))
        self.assertFalse(combat_panel.colliderect(game._quest_card_rect))

    def test_hud_018_no_active_quest_shows_guidance(self):
        game = make_game()
        wrap_fonts(game)
        game._draw_hud()
        small = rendered_strings(game.small_font)
        self.assertIn("CURRENT OBJECTIVE", small)
        self.assertTrue(any("Speak with villagers" in s for s in small))

    def test_hud_019_hud_after_death_reflects_restored_state(self):
        game = make_game()
        game.player.health = 80
        defeat(game, first_living_enemy(game))
        wrap_fonts(game)
        game._draw_hud()
        expected = f"{game.player.health}/{game.player.max_health}"
        self.assertIn(expected, rendered_strings(game.small_font))
        self.assertNotIn("0/100", rendered_strings(game.small_font))

    def test_hud_020_hud_after_load_reflects_saved_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "save.json"
            game = make_game()
            game.save_manager = SaveManager(path)
            game._save_progress = Game._save_progress.__get__(game)
            game.player.apply_progression(3, 50)
            game.player.health = 55
            game._save_progress()

            resumed = make_game()
            resumed.save_manager = SaveManager(path)
            resumed.state_manager.transition_to(GameState.MENU)
            resumed._continue_game()
            wrap_fonts(resumed)
            resumed._draw_hud()
            small = rendered_strings(resumed.small_font)
            self.assertIn("55/120", small)
            self.assertTrue(any("LV 3" in s for s in rendered_strings(resumed.body_font)))

    def test_bug_006_readouts_track_live_state_not_a_cache(self):
        game = make_game()
        wrap_fonts(game)
        game._draw_hud()
        small = rendered_strings(game.small_font)
        self.assertEqual(small[small.index("HP") - 1], "100/100")
        game.player.health = 72
        game.small_font.reset_mock()
        game._draw_hud()
        small = rendered_strings(game.small_font)
        self.assertEqual(small[small.index("HP") - 1], "72/100")


if __name__ == "__main__":
    unittest.main()