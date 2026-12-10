"""Shared headless fixtures for the respawn / HUD / minimap regression suites.

Not collected by unittest discovery (filename does not match test*.py).
"""

from __future__ import annotations

import os
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.art.fonts.ui import create_ui_fonts
from onikage.campaign import CampaignProgress, REGION_ORDER
from onikage.combat import RealtimeCombat
from onikage.encounters import EncounterDirector
from onikage.game import Game
from onikage.game_state import GameManager, GameState
from onikage.player import Player
from onikage.quest_content import QUEST_DEFINITIONS
from onikage.quests import QuestLog
from onikage.village import VillageWorld

pygame.display.init()
pygame.font.init()
if pygame.display.get_surface() is None:
    pygame.display.set_mode((320, 240))


def make_game(world=None) -> Game:
    pygame.display.init()
    pygame.font.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((320, 240))
    game = Game.__new__(Game)
    game.world = world if world is not None else VillageWorld()
    game.player = Player(*game.world.ENTRY_POINT)
    game.quest_log = QuestLog()
    game.quest_log.register_all(QUEST_DEFINITIONS)
    game.campaign = CampaignProgress(unlocked_regions=list(REGION_ORDER))
    game.campaign.current_region = getattr(game.world, "REGION_ID", "kagehama_village")
    game.state_manager = GameManager()
    game.state_manager.transition_to(GameState.EXPLORATION)
    game.region_states = {}
    game.camera = pygame.Vector2()
    game.notice = ""
    game.notice_time = 0.0
    game.audio = Mock()
    game._save_progress = Mock(return_value=True)
    game.journal_selection = 0
    game.journal_scroll = 0
    game.screen = pygame.Surface(Game.SCREEN_SIZE)
    game.overlay_surface = pygame.Surface(Game.SCREEN_SIZE, pygame.SRCALPHA)
    game.title_font, game.body_font, game.small_font = create_ui_fonts()
    game.encounter_director = EncounterDirector()
    game.combat = None
    game._combat_checkpoint = None
    game.dialogue = Mock()
    game.dialogue.active = False
    game.visual_time = 0.0
    game.play_seconds = 0.0
    game.pending_quest_id = None
    game.fullscreen = False
    game._minimap_cache_key = None
    game._minimap_base = None
    game._minimap_mask = None
    game._minimap_scale_data = (0, 0, 0, 0)
    game._minimap_world_ref = None
    game._quest_card_rect = None
    game._slash_effect_started = -1.0
    game._slash_effect_heavy = False
    game._slash_effect_mask = None
    game._slash_effect_direction = "down"
    game.menu = Mock()
    game.save_manager = Mock()
    game.final_choice_index = 0
    game.final_choice_save_succeeded = None
    return game


def first_living_enemy(game: Game):
    return next(enemy for enemy in game.world.visible_enemies if enemy.health > 0)


def engage(game: Game, enemy) -> RealtimeCombat:
    """Run the real engagement path so a combat checkpoint is captured."""
    game._engage_enemy(enemy)
    return game.combat


def force_result(game: Game, result: str) -> None:
    game.combat.finished = True
    game.combat.result = result


def defeat(game: Game, enemy) -> None:
    engage(game, enemy)
    force_result(game, "defeat")
    game._resolve_combat()


def rendered_strings(font_mock: Mock) -> list[str]:
    return [call.args[0] for call in font_mock.render.call_args_list]